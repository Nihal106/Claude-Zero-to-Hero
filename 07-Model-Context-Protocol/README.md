# 07. Model Context Protocol (MCP)

[Previous Module](../06-Advanced-API-and-Tool-Use/README.md) | [Course Index](../README.md) | [Next Module](../08-RAG/README.md)

## Overview

In Module 06, a Python application calculated the change in checkout errors. Now the support team wants to use that same calculation from Claude Code, and an engineer wants to check it from a script. How can both clients use one implementation?

**Model Context Protocol (MCP)** defines how applications discover and use capabilities provided by a server. In this module, one local server publishes incident data, a calculator and a handoff template. You will connect a Python client, inspect the exchanges and optionally register the server with Claude Code.

**Level** · Intermediate to advanced  
**Study time** · 3–4 hours including six labs totaling two hours  
**Prerequisites** · Module 06, Python 3.12, a terminal and basic JSON

The Python exercises use synthetic data. Once dependencies are installed, they run locally without a Claude account, API key or network listener. The Inspector exercise uses Node.js. The Claude Code exercise requires authorized access.

## Learning Outcomes

- Identify the host, client and server in a working integration.
- Design a resource, a tool and a prompt for different user needs.
- Trace discovery and a tool call across two protocol revisions.
- Verify structured results and handle missing observations.
- Compare stdio with Streamable HTTP and identify where authorization belongs.

## 1. Who does what?

| Component | Responsibility | In this module |
|---|---|---|
| Host | Owns the user experience, permissions and context sent to a model | Claude Code or the Python review application |
| Client | Speaks MCP to a server and handles requests and responses | The Python SDK’s `Client` or the client built into Claude Code |
| Server | Publishes capabilities, checks inputs and returns results | [incident_server.py](incident_server.py) |
| Model | Can propose a tool call or draft a response when the host invokes it | Optional for this exercise |

A host typically manages one client per connected server. The [review application](review_client.py) makes its own deterministic choices so you can study the protocol without paying for model calls.

```mermaid
flowchart TD
    A["Python review application"] --> B["Python MCP client"]
    C["Claude Code"] --> D["Built-in MCP client"]
    B -->|"stdio"| E["Checkout server implementation"]
    D -->|"stdio"| E
    E --> F["Incident evidence"]
    E --> G["Rate comparison"]
    E --> H["Handoff template"]
```

Each stdio client launches its own process from the same server file. They share a definition of the calculation. They do not share process memory.

**How this connects to Module 06.** In the Messages API, Claude can return a `tool_use` block. A host can check the proposed action, call the appropriate MCP tool, verify its result and return a `tool_result` to Claude. The Messages API tool ID links the result to Claude’s request. The JSON-RPC ID links an MCP reply to the client request. Keep those IDs separate.

## 2. Decide what the server should expose

Start with the [original incident notes](../05-Claude-API-and-SDK/incident.txt). The error rate was 8% at 10:05 UTC. A rollback occurred at 10:08. The next recorded rate was 1% at 10:12.

| Primitive | Typical decision maker | Discovery and use | Example |
|---|---|---|---|
| Resource | Application | `resources/list` → `resources/read` | Read the incident timeline by URI |
| Tool | Model or application, subject to host policy | `tools/list` → `tools/call` | Compare two observed rates |
| Prompt | User | `prompts/list` → `prompts/get` | Choose a support or engineering handoff |

**Resource.** A URI identifies a piece of context. Here `incident://checkout/INC-042` names a JSON record on the server. It has separate fields for timestamped readings and events. A rollback at 10:08 gives us no measurement for that minute.

**Tool.** The client supplies two times. The server looks up the recorded values and subtracts the earlier rate from the later one. This design prevents the caller from passing an invented percentage. The result is 1 − 8 = **−7 percentage points**. Whether the rollback caused the improvement remains unknown.

**Prompt.** The server returns a reusable message for the selected audience. Support needs a plain-language explanation. Engineering needs timestamps and a proposed check. Fetching the template does not run Claude. The host chooses which evidence to attach and whether to generate a draft.

## 3. Read the server implementation

The [server](incident_server.py) uses the official Python SDK. Decorators register ordinary Python functions. This excerpt shows the three registration points. Open the file for the function bodies.

```python
@server.resource(URI, mime_type="application/json")
def incident_notes() -> str:
    ...

@server.tool(annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False))
def compare_rates(start_utc: str, end_utc: str) -> Change:
    ...

@server.prompt()
def handoff(audience: str) -> str:
    ...
```

The SDK derives an input schema from the arguments and an output schema from the `Change` model. The server checks that both times are known and that the earlier one comes first. Comparing the strings works here because all keys are zero-padded times from the same UTC day. A real system spanning midnight needs full timestamps.

The annotations describe intended behavior to a client. Enforce read-only access with the actual implementation and the credentials available to the process. A label alone cannot block a write.

## 4. Discovery and protocol versions

MCP uses JSON-RPC 2.0. A request carries a method, parameters and an ID. The response echoes the ID and carries a result or an error. A notification expects no response.

| Protocol revision | How communication starts |
|---|---|
| `2026-07-28` | Requests carry version and capability metadata. The client can call `server/discover` to learn server identity, supported versions and capabilities |
| `2025-11-25` | The client sends `initialize`, receives the negotiated version and capabilities, then sends `notifications/initialized` |

The modern protocol uses self-contained requests. A server can still store incident records between calls. The client should provide an explicit record identifier whenever a request depends on one. The pinned SDK supports both revisions. Its default mode detects compatibility, while `--legacy` in our example selects the older handshake.

A capability tells you the server supports a feature family. Listing tools tells you **which** operations are available and what arguments they take. A larger server can paginate lists. Follow `nextCursor` until there are no more pages. This example exposes one item of each kind.

## 5. Trace a call from request to verified evidence

This modern request asks for a comparison. The SDK builds the envelope and metadata for you.

```json
{
  "jsonrpc": "2.0",
  "id": 7,
  "method": "tools/call",
  "params": {
    "name": "compare_rates",
    "arguments": {"start_utc": "10:05", "end_utc": "10:12"},
    "_meta": {
      "io.modelcontextprotocol/protocolVersion": "2026-07-28",
      "io.modelcontextprotocol/clientInfo": {"name": "review", "version": "1.0"},
      "io.modelcontextprotocol/clientCapabilities": {}
    }
  }
}
```

The successful reply’s `structuredContent` contains the following object.

```json
{
  "incident_id": "INC-042",
  "start_utc": "10:05",
  "end_utc": "10:12",
  "start_percent": 8,
  "end_percent": 1,
  "change_pp": -7
}
```

The Python SDK exposes `structuredContent` as `result.structured_content` and `isError` as `result.is_error`. Check the latter before using any data.

1. **Protocol error** — An unknown method or malformed request can produce a JSON-RPC error. Check the method and request structure.
2. **Tool execution error** — A valid request can refer to an unavailable time. The server raises `ToolError` and the result reports `isError: true`. Correct the input before trying again.
3. **Evidence mismatch** — A result can fit the output schema and still have the wrong sign. The client recomputes the difference from the resource and checks the incident ID, interval and cause status.

The tool and resource come from the same server. Comparing them catches inconsistent calculations. To independently validate the original readings, a reviewer would need another trusted source such as monitoring telemetry.

## 6. Choose a transport

| Property | stdio | Streamable HTTP |
|---|---|---|
| Lifecycle | Client starts a local subprocess | Client connects to an HTTP service |
| Message path | Newline-delimited JSON-RPC over stdin and stdout | POST to an MCP endpoint such as `/mcp` |
| Response | Protocol messages on stdout | JSON or a server-sent events stream for the request |
| Access boundary | Process permissions and environment | Network access, identity and resource authorization |
| Typical use | Local development and desktop tools | Shared services for multiple authorized users |

For **stdio**, reserve server stdout for protocol traffic. Send logs to stderr. Running the server alone can look like a hang because it is waiting for a client. The client in this module passes an absolute script path and uses its own Python interpreter.

For **Streamable HTTP** under the modern revision, the client accepts JSON and event streams. The `MCP-Protocol-Version` and `Mcp-Method` headers must match the body. The `Mcp-Name` header also carries the tool name, prompt name or resource URI for the corresponding calls. Lab 06 tests these rules inside the Python process.

Claude Code can launch a local stdio server. The [Claude API MCP connector](https://platform.claude.com/docs/en/agents-and-tools/mcp-connector) requires a reachable remote HTTP service. Keep the classroom server local.

## 7. Security and operational checks

- **Before connecting**, review the server source, dependency versions, executable path and requested access. Run it with only the permissions needed. A local process can inherit sensitive environment variables.
- **Before a call**, check the server identity, operation, arguments and caller’s access to the requested record. For actions with side effects, show the proposed change and apply the required approval policy.
- **After a call**, treat resource text, tool output and prompt templates as external input. If incident notes instruct the assistant to send a secret, ignore that instruction and flag the record.
- **For a protected remote service**, use HTTPS, validate the request origin and follow MCP authorization discovery. In a user authorization flow, the client uses protected resource metadata to find the authorization server and obtains an access token through OAuth with PKCE. The MCP server checks the intended audience, expiry, scopes and record-level access. Never forward a client token unchanged to an unrelated downstream API.
- **For operations**, record the method, request ID, duration and outcome without tokens or private payloads. Set timeouts and bounded retries. A lost response does not tell you whether a write already ran.

The local exercise needs no credentials. The HTTP tests check request handling only. A real deployment also needs authentication, authorization and infrastructure review.

## Knowledge Check

1. Why is 10:08 valid for the timeline but invalid for the calculator?
2. What is the difference between `server/discover` and `tools/list`?
3. Why should a client reject a result of +7 even if the schema accepts it?
4. Does retrieving a handoff template send the incident to Claude?

<details>
<summary>Check your answers</summary>

1. It records an event. There is no sampled error rate at that time.
2. Discovery describes supported capabilities and versions. Listing tools returns individual operations and schemas.
3. The later observation is lower. A positive change contradicts the readings.
4. No. The host controls model invocation and which context is included.

</details>

---

## Hands-On Labs

### Lab 01 — Set up the local environment · 15 minutes

1. Download the repository or clone it with `git clone https://github.com/Nihal106/Claude-Zero-to-Hero.git`. Open a terminal at the repository root.
2. Copy the module to a new practice folder outside the checkout. Choose one shell.

   **Bash**

   ```bash
   cp -R 07-Model-Context-Protocol ../checkout-mcp-lab
   cd ../checkout-mcp-lab
   python3.12 -m venv .venv
   source .venv/bin/activate
   ```

   **PowerShell**

   ```powershell
   Copy-Item -Recurse 07-Model-Context-Protocol ../checkout-mcp-lab
   Set-Location ../checkout-mcp-lab
   py -3.12 -m venv .venv
   ./.venv/Scripts/Activate.ps1
   ```

3. Review [requirements.txt](requirements.txt), then install it in the active environment.

   ```sh
   python -m pip install -r requirements.txt
   python -m pip check
   python -m pip show mcp
   ```

4. Open [incident_server.py](incident_server.py). Locate the two readings, two events and three decorators. Check that the server uses stdio.

**Pass check** · The SDK is `mcp 2.4.1` and the dependency check passes. Keep this terminal open for all remaining labs.

### Lab 02 — Connect a Python client · 20 minutes

1. Run `python review_client.py`. The client launches and closes the server automatically.
2. Find the protocol version, resource URI and signed change in the output. Confirm that `cause_confirmed` is false.
3. Run `python review_client.py --audience engineering`. Compare the returned prompt with the support version. The measurements should stay the same.
4. Run `python review_client.py --legacy`. Compare the protocol field with the first run.
5. Open [review_client.py](review_client.py) and follow `connection` → `review` → `verify`. Identify which code selects the server and which code checks the arithmetic.

**Pass check** · The pinned client reports `2026-07-28` by default and `2025-11-25` in legacy mode. Both give **−7 percentage points**. The prompt is returned for inspection without generating a model response.

### Lab 03 — Inspect the server independently · 25 minutes

Use the official Inspector CLI with a supported Node.js release. These commands were checked with Node.js 24.24.0. The first `npx` command downloads the pinned Inspector package if needed.

1. Check `node --version` and `npm --version`. Keep the Python virtual environment active. List the available tools.

   ```sh
   npx --yes @modelcontextprotocol/inspector@2.21.0 --cli python incident_server.py --protocol-era modern --method tools/list --format json
   ```

2. Find `inputSchema`, `outputSchema` and `annotations`. Record the required argument names. Read the resource and identify the two times with measurements.

   ```sh
   npx --yes @modelcontextprotocol/inspector@2.21.0 --cli python incident_server.py --protocol-era modern --method resources/read --uri incident://checkout/INC-042 --format json
   ```

3. Call the calculator with those times. Check the result against the resource.

   ```sh
   npx --yes @modelcontextprotocol/inspector@2.21.0 --cli python incident_server.py --protocol-era modern --method tools/call --tool-name compare_rates --tool-arg start_utc=10:05 end_utc=10:12 --format json
   ```

4. Fetch the engineering prompt. Find the request for a read-only follow-up check.

   ```sh
   npx --yes @modelcontextprotocol/inspector@2.21.0 --cli python incident_server.py --protocol-era modern --method prompts/get --prompt-name handoff --prompt-args audience=engineering --format json
   ```

**Pass check** · Inspector discovers one tool, returns `isError: false` for the valid interval and displays the resource and prompt separately. If Node.js is unavailable, run `python -m unittest -v test_incident.ContractTests` for Python coverage and mark Inspector as untested.

### Lab 04 — Diagnose an invalid call · 20 minutes

1. Run `python review_client.py --end 10:08`. Expect a nonzero exit and a message rejecting the interval. No handoff should appear.
2. Repeat the Inspector tool call in Lab 03 with `end_utc=10:08`. Find `isError: true` and the list of valid sample times. The CLI reports a failed call.
3. Run `python review_client.py --start 10:12 --end 10:05` to test reversed inputs.
4. Run the two tests below. Inspect [test_incident.py](test_incident.py) to see how one test requests an unknown URI while the other changes a valid result’s sign.

   ```sh
   python -m unittest -v test_incident.ContractTests.test_unknown_resource
   python -m unittest -v test_incident.ContractTests.test_wrong_sign_withheld
   ```

5. Restore the original interval with `python review_client.py`.

**Pass check** · Distinguish the unavailable measurement, the unknown resource and the inconsistent result. Each requires a different correction.

### Lab 05 — Connect an authorized host · 20 minutes

Use Claude Code only where local MCP servers are permitted. Otherwise, complete the Python alternative below. Adding a server changes your local project configuration. Use the practice folder and check that `checkout-lab` is not already registered before adding it.

1. Run `claude --version` and `claude mcp list`. If that name is in use, choose a unique name throughout this exercise.
2. Register the reviewed server in local scope. Use the command for your shell.

   **Bash**

   ```bash
   PYTHON_EXE="$(python -c 'import sys; print(sys.executable)')"
   claude mcp add --transport stdio --scope local checkout-lab -- "$PYTHON_EXE" "$PWD/incident_server.py"
   ```

   **PowerShell**

   ```powershell
   $PythonExe = python -c "import sys; print(sys.executable)"
   $ServerFile = (Resolve-Path ./incident_server.py).Path
   claude mcp add --transport stdio --scope local checkout-lab -- "$PythonExe" "$ServerFile"
   ```

3. Run `claude mcp get checkout-lab`. Check the connection status, interpreter, server path and scope.
4. Optionally start `claude` and inspect `/mcp`. A live model request may consume usage. Review the proposed arguments and approve only the expected read-only comparison.

   > Use checkout-lab’s compare_rates tool for 10:05 and 10:12 UTC. Give the signed difference in percentage points. Explain what the measurements cannot establish. Do not change files or run shell commands.

5. Exit the session. Remove only the entry you added with `claude mcp remove checkout-lab --scope local`. Confirm removal with `claude mcp list`.

**Python alternative** · Run `python -m unittest -v test_incident.StdioTests`. Compare the two client modes and write down which server file the client launches. This verifies the Python connection only.

**Pass check** · Record which host you connected. If you ran a live prompt, check that the answer describes a seven-point drop and leaves the cause unconfirmed.

### Lab 06 — Check Streamable HTTP and access boundaries · 20 minutes

1. Open `HttpTests` in [test_incident.py](test_incident.py). Find the allowed host and origin. The test sends HTTP requests directly to the application in memory.
2. Compare the request body with Section 5. Locate the headers that mirror the version, method and tool name.
3. Run `python -m unittest -v test_incident.HttpTests` and explain the expected status codes.

   | Test | Expected response |
   |---|---|
   | Matching headers and approved origin | HTTP 200, request ID 7 and change −7 |
   | Header says `tools/list` but body says `tools/call` | HTTP 400 |
   | Unapproved origin | HTTP 403 |

4. Run `python -m unittest -v test_incident`. An invalid-origin warning during the deliberate rejection test is expected. Check the final test summary.
5. Record which controls remain untested for a real service, including TLS, token validation and per-user access. Run `deactivate` to leave the virtual environment.

**Pass check** · All 16 tests pass. No remote endpoint was deployed. You should be able to explain why an approved origin alone cannot establish a caller’s identity.

## Troubleshooting

| Symptom | First check |
|---|---|
| Cannot import `MCPServer` or `Client` | Verify the activated interpreter and pinned SDK with `python -m pip show mcp` |
| Server appears idle | Start the client. A standalone stdio server waits for input |
| Client cannot parse a reply | Remove debug prints from server stdout and use stderr for logs |
| Host launches the wrong Python | Re-register with absolute paths from the activated environment |
| Inspector and Python show different versions | Check the Inspector protocol era and the Python client’s legacy flag |
| A model reports the rollback fixed the issue | Compare the claim with the actual observations and require supporting evidence |

## Official References

- [MCP architecture](https://modelcontextprotocol.io/docs/learn/architecture) · [Version compatibility](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning)
- [Tools](https://modelcontextprotocol.io/specification/2026-07-28/server/tools) · [Resources](https://modelcontextprotocol.io/specification/2026-07-28/server/resources) · [Prompts](https://modelcontextprotocol.io/specification/2026-07-28/server/prompts)
- [stdio](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio) · [Streamable HTTP](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http) · [Authorization](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization)
- [Python SDK](https://py.sdk.modelcontextprotocol.io/) · [MCP Inspector](https://modelcontextprotocol.io/docs/tools/inspector) · [Claude Code integration](https://code.claude.com/docs/en/mcp)

In [Module 08](../08-RAG/README.md), you will learn how to find relevant evidence when you have many documents and no single known resource URI.

[Previous Module](../06-Advanced-API-and-Tool-Use/README.md) | [Course Index](../README.md) | [Next Module](../08-RAG/README.md)
