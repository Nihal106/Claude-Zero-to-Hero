"""Connect to the local checkout server. No LLM, API key or listening port."""

import argparse
import asyncio
import json
import sys
from pathlib import Path

from mcp import MCPError
from mcp.client import Client
from mcp.client.stdio import StdioServerParameters

URI = "incident://checkout/INC-042"
SERVER = Path(__file__).resolve().with_name("incident_server.py")


def connection(legacy=False):
    process = StdioServerParameters(command=sys.executable, args=[str(SERVER)])
    return Client(process, mode="legacy" if legacy else "auto", read_timeout_seconds=15)


def verify(notes, result, start, end):
    """Check the incident, times, units and calculation against the source."""
    if result.is_error:
        raise ValueError("Tool rejected the interval. Check the sample times and order.")
    rates = notes["http_5xx_percent"]
    if start not in rates or end not in rates or start >= end:
        raise ValueError("Invalid measurement interval.")
    expected = {
        "incident_id": "INC-042", "start_utc": start, "end_utc": end,
        "start_percent": rates[start], "end_percent": rates[end],
        "change_pp": rates[end] - rates[start],
    }
    if (notes["incident_id"] != "INC-042" or notes["cause_confirmed"] is not False
            or result.structured_content != expected):
        raise ValueError("Tool result conflicts with the source.")
    return expected


async def review(client, start, end, audience):
    tools = (await client.list_tools()).tools
    resources = (await client.list_resources()).resources
    prompts = (await client.list_prompts()).prompts
    if not (any(t.name == "compare_rates" for t in tools)
            and any(str(r.uri) == URI for r in resources)
            and any(p.name == "handoff" for p in prompts)):
        raise ValueError("The expected incident tool, resource or prompt is missing.")

    data = await client.read_resource(URI)
    notes = json.loads(data.contents[0].text)
    result = await client.call_tool("compare_rates", {"start_utc": start, "end_utc": end})
    checked = verify(notes, result, start, end)
    prompt = await client.get_prompt("handoff", {"audience": audience})
    return {
        "protocol": client.protocol_version,
        "source": URI,
        "measurement": checked,
        "cause_confirmed": notes["cause_confirmed"],
        "prompt_for_review": prompt.messages[0].content.text,
    }


async def main(args):
    async with connection(args.legacy) as client:
        try:
            return await review(client, args.start, args.end, args.audience)
        except (MCPError, ValueError, TimeoutError) as error:
            # Exit the SDK context normally so its subprocess can finish cleanup.
            failure = str(error)
    raise SystemExit(f"Review stopped. {failure}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", default="10:05")
    parser.add_argument("--end", default="10:12")
    parser.add_argument("--audience", choices=["support", "engineering"], default="support")
    parser.add_argument("--legacy", action="store_true", help="Exercise the older handshake")
    try:
        print(json.dumps(asyncio.run(main(parser.parse_args())), indent=2))
    except (MCPError, OSError, TimeoutError, ExceptionGroup):
        sys.exit("Connection failed. Check the server path, interpreter and SDK version.")
