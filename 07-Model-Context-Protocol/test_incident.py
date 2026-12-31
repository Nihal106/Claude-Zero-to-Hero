"""Run with python -m unittest -v test_incident. All requests stay local."""

import json
import unittest

import httpx2
from mcp import MCPError
from mcp.client import Client
from mcp.server.transport_security import TransportSecuritySettings

from incident_server import server
from review_client import URI, connection, review, verify

START, END = "10:05", "10:12"
VALID = {"start_utc": START, "end_utc": END}


class ContractTests(unittest.IsolatedAsyncioTestCase):
    """Exercise the MCP request handlers in memory."""

    async def test_advertised_capabilities(self):
        async with Client(server) as client:
            caps = client.server_capabilities
            for name in ("tools", "resources", "prompts"):
                self.assertIsNotNone(getattr(caps, name))

    async def test_tool_contract(self):
        async with Client(server) as client:
            tools = (await client.list_tools()).tools
            self.assertEqual([t.name for t in tools], ["compare_rates"])
            self.assertTrue(tools[0].annotations.read_only_hint)
            self.assertEqual(set(tools[0].input_schema["required"]), set(VALID))
            self.assertIn("change_pp", tools[0].output_schema["required"])

    async def test_resource_separates_events_from_samples(self):
        async with Client(server) as client:
            data = await client.read_resource(URI)
            notes = json.loads(data.contents[0].text)
            self.assertEqual(notes["http_5xx_percent"], {START: 8, END: 1})
            self.assertIn("10:08", notes["events"])
            self.assertIs(notes["cause_confirmed"], False)

    async def test_unknown_resource(self):
        async with Client(server) as client:
            with self.assertRaises(MCPError):
                await client.read_resource("incident://checkout/INC-999")

    async def test_signed_change(self):
        async with Client(server) as client:
            result = await client.call_tool("compare_rates", VALID)
            self.assertFalse(result.is_error)
            self.assertEqual(result.structured_content["change_pp"], -7)

    async def test_event_is_not_a_sample(self):
        async with Client(server) as client:
            result = await client.call_tool("compare_rates", {**VALID, "end_utc": "10:08"})
            self.assertTrue(result.is_error)
            self.assertIn("No sample", result.content[0].text)
            self.assertIsNone(result.structured_content)

    async def test_reversed_or_equal_times(self):
        async with Client(server) as client:
            for start in (START, END):
                with self.subTest(start=start):
                    result = await client.call_tool(
                        "compare_rates", {"start_utc": start, "end_utc": START}
                    )
                    self.assertTrue(result.is_error)
                    self.assertIn("earlier", result.content[0].text)

    async def test_missing_argument(self):
        async with Client(server) as client:
            result = await client.call_tool("compare_rates", {"start_utc": START})
            self.assertTrue(result.is_error)

    async def test_prompt_audiences(self):
        async with Client(server) as client:
            for audience, phrase in [("support", "plain language"), ("engineering", "read-only")]:
                prompt = await client.get_prompt("handoff", {"audience": audience})
                self.assertEqual(prompt.messages[0].role, "user")
                self.assertIn(phrase, prompt.messages[0].content.text)
                self.assertIn("unconfirmed", prompt.messages[0].content.text)

    async def test_wrong_sign_withheld(self):
        async with Client(server) as client:
            data = await client.read_resource(URI)
            result = await client.call_tool("compare_rates", VALID)
            result.structured_content["change_pp"] = 7
            with self.assertRaisesRegex(ValueError, "conflicts"):
                verify(json.loads(data.contents[0].text), result, START, END)

    async def test_failed_call_does_not_create_a_report(self):
        async with Client(server) as client:
            with self.assertRaisesRegex(ValueError, "rejected"):
                await review(client, START, "10:08", "support")


class StdioTests(unittest.IsolatedAsyncioTestCase):
    """Each test starts and closes an actual server subprocess."""

    async def check_version(self, legacy, expected):
        async with connection(legacy) as client:
            report = await review(client, START, END, "engineering")
        self.assertEqual(report["protocol"], expected)
        self.assertEqual(report["measurement"]["change_pp"], -7)
        self.assertIs(report["cause_confirmed"], False)

    async def test_modern_stdio(self):
        await self.check_version(False, "2026-07-28")

    async def test_legacy_stdio(self):
        await self.check_version(True, "2025-11-25")


class HttpTests(unittest.IsolatedAsyncioTestCase):
    """Run the HTTP handler in memory. No socket, remote service or OAuth token."""

    async def post(self, **overrides):
        settings = TransportSecuritySettings(
            enable_dns_rebinding_protection=True,
            allowed_hosts=["localhost"],
            allowed_origins=["https://review.example"],
        )
        app = server.streamable_http_app(json_response=True, transport_security=settings)
        headers = {
            "Accept": "application/json, text/event-stream",
            "MCP-Protocol-Version": "2026-07-28",
            "Mcp-Method": "tools/call",
            "Mcp-Name": "compare_rates",
            "Origin": "https://review.example",
            **overrides,
        }
        body = {
            "jsonrpc": "2.0", "id": 7, "method": "tools/call",
            "params": {
                "name": "compare_rates", "arguments": VALID,
                "_meta": {
                    "io.modelcontextprotocol/protocolVersion": "2026-07-28",
                    "io.modelcontextprotocol/clientInfo": {"name": "review", "version": "1.0"},
                    "io.modelcontextprotocol/clientCapabilities": {},
                },
            },
        }
        async with app.router.lifespan_context(app):
            transport = httpx2.ASGITransport(app=app)
            async with httpx2.AsyncClient(transport=transport, base_url="http://localhost") as http:
                return await http.post("/mcp", headers=headers, json=body)

    async def test_valid_request(self):
        response = await self.post()
        self.assertEqual(response.status_code, 200)
        reply = response.json()
        self.assertEqual(reply["id"], 7)
        self.assertEqual(reply["result"]["structuredContent"]["change_pp"], -7)

    async def test_mismatched_method(self):
        response = await self.post(**{"Mcp-Method": "tools/list"})
        self.assertEqual(response.status_code, 400)

    async def test_unapproved_origin(self):
        response = await self.post(Origin="https://other.example")
        self.assertEqual(response.status_code, 403)


if __name__ == "__main__":
    unittest.main()
