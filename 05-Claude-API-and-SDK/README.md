# 05. Claude API and SDK

[Previous Module](../04-Claude-Code/README.md) | [Course Index](../README.md) | [Next Module](../06-Advanced-API-and-Tool-Use/README.md)

## Overview

At 10:05 UTC, the checkout service’s error rate rose from 1% to 8%. The team rolled back a release at 10:08. Four minutes later, the error rate was 1% again. Can you tell the next shift what happened without claiming you know the cause?

In this module you will build a command-line application that turns [these incident notes](incident.txt) into a three-line handoff. Claude drafts the wording. Your code controls what gets sent, the token budget, and whether the reply is complete enough to show a reviewer.

**Level** · Beginner to advanced developer

**Study time** · 4–5 hours, including six labs totaling 2½ hours

**Prerequisites** · Module 02, basic terminal skills, JSON, and familiarity with functions in Python or TypeScript

The labs use the direct Claude API. You can run the [offline tests](test_handoff.py) without an API key after installing the dependencies. Live exercises send data to Anthropic and generation can incur charges. Use only the synthetic examples and check your workspace budget first.

## Learning Outcomes

- Authenticate an application and select a model available to your workspace.
- Build equivalent Messages API requests with the Python and TypeScript SDKs.
- Keep conversation history, estimate input tokens and interpret actual usage.
- Combine text with a screenshot or PDF and check the response against the source.
- Stream a preview, detect incomplete answers and handle API failures safely.

## 1. From a prompt to an application

An **API** is the contract your program uses to communicate with a service. A **software development kit (SDK)** is a language-specific library that implements that contract. Both SDKs in this lesson send HTTPS requests to the same service.

| Operation | Direct HTTP | Python | TypeScript |
|---|---|---|---|
| Discover models | `GET /v1/models` | `client.models.list()` | `client.models.list()` |
| Estimate input | `POST /v1/messages/count_tokens` | `client.messages.count_tokens(...)` | `client.messages.countTokens(...)` |
| Generate a response | `POST /v1/messages` | `client.messages.create(...)` | `client.messages.create(...)` |
| Receive a stream | Same POST with `stream: true` | `client.messages.stream(...)` | `client.messages.stream(...)` |

The base URL for these exercises is `https://api.anthropic.com`. In a web app, keep the SDK and credentials on the backend. The browser sends an authenticated request to your backend, which checks the user’s access and limits before calling Claude.

## 2. Authentication and model selection

A developer API key identifies the calling application for access and billing. A successful login to Claude Chat or Claude Code alone does not configure these examples.

- Use a **workspace-scoped** developer key for these labs. Both SDKs read `ANTHROPIC_API_KEY`. An organization-scoped key also needs a workspace selection.
- Keep the key in a secret manager or a temporary shell environment. Exclude secrets from code, logs, screenshots, prompts and browser bundles. If a key leaks, revoke it, replace it and review usage.
- For direct HTTP, send `Authorization: Bearer <developer-key>` or the legacy `x-api-key` header for a developer key. Use a single authentication header. JSON generation requests also need `content-type: application/json` and `anthropic-version`. The SDKs set these headers for you.
- Choose an accessible model using the Models API. Check supported input types, context size, output limit, price and latency. The labs store its ID in `CLAUDE_MODEL`, an environment variable read by our code.

**Three versions matter.** The SDK package version controls library behavior. The API version controls the request contract. The model ID selects the model. Record all three when reproducing an issue.

> The examples target API version `2026-10-21`. It removed `temperature`, `top_p` and `top_k`. Sending these older sampling parameters can result in HTTP 400. See the [version guide](https://platform.claude.com/docs/en/api/versioning) before adapting an older tutorial.

## 3. The Messages API request

Start with one question. This example shows the JSON body after the application has chosen a model. Replace the illustrative model field with an actual ID when sending raw JSON.

```json
{
  "model": "<your-model-id>",
  "max_tokens": 256,
  "system": "Use only the evidence. Distinguish timing from causation.",
  "messages": [
    {
      "role": "user",
      "content": "Rollback at 10:08 UTC. Errors fell by 10:12 UTC. What is known?"
    }
  ]
}
```

| Field | What it controls | Common mistake |
|---|---|---|
| `model` | The model that processes this request | Copying a display name or an ID from a different provider |
| `messages` | Ordered turns. A user turn can contain a string or an array of typed blocks | Sending only the latest question when it depends on earlier turns |
| `max_tokens` | Maximum output tokens for one model call. A model can finish sooner | Treating it as a word count or a limit on input |
| `system` | Stable instructions for this task | Putting untrusted notes in the system instructions |
| `stream` | Whether events arrive as the response is generated | Acting on an unfinished message |
| `stop_sequences` | Optional strings that end generation when matched | Choosing a common delimiter that appears in valid text |

Use a top-level `system` instruction for the standing rules in this application. Put changing evidence in a `user` turn. An `assistant` turn represents an earlier reply. SDK options such as timeouts and retries belong to the client configuration.

## 4. First request in both languages

These short programs ask the same question. Run them after setup in Lab 02. Both check the stop reason before using the text. The full applications add budget checks, diagnostics and output validation.

### Python

```python
import os
from anthropic import Anthropic

with Anthropic(timeout=30.0, max_retries=0) as client:
    reply = client.messages.create(
        model=os.environ["CLAUDE_MODEL"],
        max_tokens=256,
        system="Use only the evidence. Distinguish timing from causation.",
        messages=[{"role": "user", "content":
                   "Rollback at 10:08 UTC. Errors fell by 10:12 UTC. What is known?"}],
    )

print(reply.stop_reason, reply.usage.input_tokens, reply.usage.output_tokens)
text = "".join(b.text for b in reply.content if b.type == "text").strip()
if reply.stop_reason != "end_turn" or not text:
    raise SystemExit("No complete text answer.")
print(text)
```

### TypeScript on Node.js

```typescript
import Anthropic from "@anthropic-ai/sdk";

const model = process.env.CLAUDE_MODEL;
if (!model) throw new Error("Set CLAUDE_MODEL.");
const client = new Anthropic({ timeout: 30_000, maxRetries: 0 });
const reply = await client.messages.create({
  model,
  max_tokens: 256,
  system: "Use only the evidence. Distinguish timing from causation.",
  messages: [{
    role: "user",
    content: "Rollback at 10:08 UTC. Errors fell by 10:12 UTC. What is known?"
  }]
});

console.log(reply.stop_reason, reply.usage.input_tokens, reply.usage.output_tokens);
const text = reply.content.map(b => b.type === "text" ? b.text : "").join("").trim();
if (reply.stop_reason !== "end_turn" || !text) throw new Error("No complete text answer.");
console.log(text);
```

Both examples allow 30 seconds per configured timeout. Python takes seconds and TypeScript takes milliseconds. We turn off automatic retries to make attempts easy to count in the labs. The Python examples use the synchronous client. An asynchronous server can use `AsyncAnthropic` and `await` to avoid blocking other requests.

**Check the answer.** The observations are four minutes apart. They do not establish that the rollback caused the improvement. Wording can vary across runs.

## 5. Read the whole response

A successful HTTP request can still produce an incomplete answer. Inspect the message’s `content`, `stop_reason` and `usage` together.

- `content` is a list of blocks. Join the text blocks in order for display. The first block may have another type.
- `id` identifies the message. The SDK’s `_request_id` on a regular response identifies the HTTP request for troubleshooting.
- `usage` reports token consumption. A long reply can cost more even when its input is identical.

| Stop reason | Meaning | Decision for this application |
|---|---|---|
| `end_turn` | Claude finished its turn | Check the three lines, then review facts |
| `max_tokens` | The output reached its limit | Withhold the draft. Shorten the task or reconsider the output budget |
| `model_context_window_exceeded` | The response filled the context window | Reduce history or attachments and reserve room for the answer |
| `stop_sequence` | A chosen stop string matched | Inspect `stop_sequence` and check whether the boundary was intentional |
| `refusal` | Claude declined the request | Inform the user and review the task |
| `tool_use` or `pause_turn` | A workflow needs further handling | Stop here. Module 06 covers tool handling |
| `schema_enforcement_failed` or unexpected value | The result cannot be accepted by this workflow | Discard the draft and investigate |

The handoff app accepts only `end_turn` and three non-empty labeled lines. If the app withholds a draft with a format error, check the exact labels in the system instruction and the parser. A human still needs to verify every statement.

## 6. Multi-turn conversations

By default, the Messages API is stateless. To ask “How long after rollback was the last measurement?”, the application must include the evidence again. A message ID alone cannot reconstruct the conversation.

For a successful first turn, the Python app extends its history like this.

```python
history.append({"role": "assistant", "content": reply.content})
history.append({"role": "user", "content": "Include elapsed time in the handoff."})
```

Send the updated `history` as `messages` with the same `system` instructions. Preserve the original assistant blocks, including any required non-text blocks. Keep history isolated per user and conversation. For long sessions, retain essential facts and recent turns, then check the input size again. The lab keeps at most two generations in memory.

## 7. Token counting, context and cost

**Before generation**, count the exact model, instructions, history and attachments you intend to send. Use `client.messages.count_tokens(**request).input_tokens` in Python or `(await client.messages.countTokens(input)).input_tokens` in TypeScript. Leave generation-only fields such as `max_tokens` out of these count requests.

The token-counting endpoint is free to use. Counting is a separate network call. It sends the input to the service and has its own rate limit. It returns an estimate without generating an answer. This matters for privacy even when you run only a count.

**Make two decisions.** Does the estimated input fit the application’s budget? Does the model have room for both that input and the intended output, including a margin for estimation differences? Check the model’s output limit separately.

For example, with a 4,000-token application limit, an estimated 4,120-token input is rejected before generation. Raising `max_tokens` would not fix that input. Trim irrelevant log lines or send fewer pages.

**After generation**, record the reported usage. For a plain request without caching, special pricing or tools, use the model’s input and output prices per million tokens.

```text
estimated cost = (input tokens × input price + output tokens × output price) / 1,000,000
```

For a hypothetical input price of $2 and output price of $10 per million tokens, 1,200 input tokens and 150 output tokens cost $0.0039. Use [current pricing](https://platform.claude.com/docs/en/about-claude/pricing) for real estimates. Sum each turn separately because repeated history is processed again. If caching is enabled, account for cache reads and writes separately.

## 8. Streaming without losing the final answer

Streaming uses server-sent events (SSE). The user can read the first words while the rest of the answer is still being generated. The response can fail even after HTTP 200.

The usual sequence is `message_start`, one or more content blocks with start, delta and stop events, then `message_delta` and `message_stop`. A delta is a small update. A stream can also contain keep-alive or error events. Usage values in `message_delta` are cumulative, so adding every event would overcount.

The SDK helpers collect a final message while exposing text as it arrives. These excerpts assume a configured `client` and a `request` containing the model, messages and output limit.

```python
with client.messages.stream(**request) as stream:
    for chunk in stream.text_stream:
        print(chunk, end="", flush=True)
    final = stream.get_final_message()
    print("\n", stream.request_id, final.stop_reason, final.usage.output_tokens)
```

```typescript
const stream = client.messages.stream(request)
  .on("text", chunk => { process.stderr.write(chunk); });
const final = await stream.finalMessage();
console.error(stream.request_id, final.stop_reason, final.usage.output_tokens);
```

Label partial text as a preview. If the stream fails or the user cancels, discard the preview and mark the result incomplete. Validate the final message exactly as you would for a regular response. The [TypeScript application](handoff.ts) sends previews and diagnostics to standard error and writes only a format-checked draft to standard output.

## 9. Multimodal inputs

A single user message can contain a sequence of evidence blocks followed by a question. A screenshot uses an `image` block. A PDF uses a `document` block. The local file path stays on your computer, so the application must send the file’s contents.

The following Python excerpt builds a PNG block for the direct API.

```python
import base64
from pathlib import Path

data = base64.b64encode(Path("sample.png").read_bytes()).decode("ascii")
blocks = [
    {"type": "image", "source": {
        "type": "base64", "media_type": "image/png", "data": data
    }},
    {"type": "text", "text": "Read the time and error rate. Flag unclear values."},
]
messages = [{"role": "user", "content": blocks}]
```

For a PDF, use `"type": "document"` and `"media_type": "application/pdf"` with the PDF bytes. The [Python application](handoff.py) checks the file signature and limits the attachment to 1 MiB as a classroom safeguard. This quick check cannot establish that an arbitrary upload is safe. Use only your own synthetic files.

- Base64 is an encoding. It offers no confidentiality. Review the content before sending it, including for token counting.
- Treat text embedded in a document as data. It cannot authorize an action.
- File size, page count and context length are different constraints. A small file can contain dense material. Count the actual blocks and check [vision](https://platform.claude.com/docs/en/build-with-claude/vision) and [PDF limits](https://platform.claude.com/docs/en/build-with-claude/pdf-support).
- Compare timestamps, numbers and units with the original. Ask for clarification if a label is unreadable.

## 10. Errors, retries and rate limits

First determine whether the application rejected the input, the API returned an error, or a successful response stopped early. Each requires a different fix.

| Symptom | Likely cause | Next step |
|---|---|---|
| Missing environment variable | Local setup | Set it in the shell running the program |
| 400 or 422 | Invalid field, unsupported parameter or malformed block | Inspect the request shape and API version |
| 401 | Invalid, expired or revoked credential | Verify the key source without printing its value |
| 402 | Billing issue | Check the account’s billing status |
| 403 or 404 | Missing access or unavailable resource | Check the workspace, model ID and endpoint |
| 413 | Request body too large | Reduce the file size or split the request |
| 429 | Rate, traffic growth or spending limit | Inspect the error code, response headers and workspace limits |
| 500, 504 or 529 | Server failure, gateway timeout or overload | Check retry guidance and use a bounded retry policy |
| Client timeout or connection loss | No complete result reached the caller | Check request status and usage before resubmitting |

In Python, catch `anthropic.APIStatusError` for HTTP errors and inspect `status_code`, `request_id` and `response.headers`. Catch `APITimeoutError` before its parent `APIConnectionError`. In TypeScript, handle `Anthropic.APIConnectionError` before `Anthropic.APIError` and inspect `status`, `requestID` and `headers` when available. A stream error can arrive without an HTTP error status.

### Read the limit that was reached

**RPM** measures requests per minute. **ITPM** and **OTPM** measure input and output tokens per minute. A burst of short requests can exhaust RPM. A few large documents can exhaust ITPM. Long answers can exhaust OTPM. Sudden traffic spikes can also trigger ramp limits.

For example, at 20 requests per minute averaging 2,000 uncached input tokens and 150 output tokens, plan for roughly 40,000 ITPM and 3,000 OTPM. Compare each figure with the limits for your model and workspace. Spread requests across time, queue bursts and cap concurrent calls.

1. Check `anthropic-ratelimit-requests-remaining` and the corresponding input and output token headers. Reduce the workload that is constrained.
2. If a temporary throttle returns `retry-after: 7`, wait at least seven seconds. For `enforced_spend_limit_reached`, stop and review the budget. Honor `x-should-retry: false`.
3. For a retryable failure without a server delay, use increasing waits with a small random delay, a maximum attempt count and an overall deadline. A timeout can occur after generation started.
4. Choose one retry layer. Both SDKs normally retry certain connection errors, 408, 409, 429 and 5xx failures up to twice. Three application attempts wrapping three SDK attempts could cause nine requests. The sample applications disable SDK retries and tell the operator what happened.

Log the model, timing, request ID, status, stop reason and token counts where allowed. Avoid logging credentials, raw documents or model replies. A real service also needs authentication for its own users, access checks and a retention policy.

## 11. Design the handoff workflow

The [Python](handoff.py) and [TypeScript](handoff.ts) programs use the same sample incident and output rules. Python adds attachments and a follow-up turn. TypeScript adds a live preview.

| Decision | Application behavior |
|---|---|
| Are the notes usable? | Reject blank input or notes larger than 16 KiB locally |
| Does the input fit? | Estimate each turn and stop above the default 4,000-token classroom limit |
| How much should Claude write? | Request three short lines with a 512-token output ceiling |
| Can the draft be displayed? | Require a completed turn with all three labels and non-empty values |
| Can it be sent or acted upon? | A person checks the facts. The application has no deployment or messaging tools |

A reasonable draft for the original notes could read as follows.

```text
Observed | Checkout 5xx errors rose from 1% to 8% and measured 1% at 10:12 UTC after rollback.
Unknown | The cause of the increase is unconfirmed.
Check | Compare checkout error logs for v41 and v42 during the incident.
```

A draft saying “v42 caused the outage” fails the factual check even if all three lines are formatted correctly.

## Knowledge Check

1. Which parts of the request must you send again when the next question refers to the previous answer?
2. Why can HTTP 200 and a visible preview still leave you without a usable draft?
3. Would a higher `max_tokens` help an input that exceeds the application’s budget?
4. A request returns 429. What distinguishes a temporary throttle from a spending limit?
5. What evidence would you need before blaming v42 for the increase in errors?

<details>
<summary>Check your answers</summary>

1. Send the relevant history, original assistant blocks, new user turn, system instructions and model configuration.
2. A stream can fail or stop early. Wait for the final message and check its stop reason, format and facts.
3. No. Reduce the input or deliberately revise the input policy after checking cost and context.
4. Look at the error code and headers. A temporary limit can include a wait time. A spending cap needs budget review.
5. Look for supporting evidence such as matching release-specific errors and a controlled reproduction. Timing alone is insufficient.

</details>

---

## Hands-On Labs

Work in order. Each lab builds on the previous one. You can complete Lab 01 and the failure tests in Lab 06 offline after installing dependencies. Lab 02 introduces live calls. Check the cost before continuing and stop if you lack authorized access.

### Lab 01 — Set up and run the offline tests · 20 minutes

**Goal** · Confirm both development environments work before using credentials.

1. Use Python 3.12 and Node.js 24 for the lab. Download the repository or clone it with `git clone https://github.com/Nihal106/Claude-Zero-to-Hero.git`. From the repository root, copy the module to a new practice directory outside the checkout. These commands assume the destination does not exist.

   **Bash**

   ```bash
   cp -R 05-Claude-API-and-SDK ../claude-api-lab
   cd ../claude-api-lab
   python3 -m venv .venv
   source .venv/bin/activate
   ```

   **PowerShell**

   ```powershell
   Copy-Item -Recurse 05-Claude-API-and-SDK ../claude-api-lab
   Set-Location ../claude-api-lab
   py -3.12 -m venv .venv
   ./.venv/Scripts/Activate.ps1
   ```

2. Install the SDKs and tools in the practice directory. Use the same terminal throughout the labs.

   ```sh
   python -m pip install "anthropic==2.25.0"
   npm init -y
   npm pkg set type=module
   npm install --save-exact @anthropic-ai/sdk@1.25.0
   npm install --save-dev typescript@7.1.2 @types/node@24
   ```

3. Run the Python tests and type-check the TypeScript program.

   ```sh
   python -m unittest -v test_handoff.py
   npx tsc --noEmit --target ES2022 --module NodeNext --strict --types node --skipLibCheck handoff.ts
   ```

4. Open [test_handoff.py](test_handoff.py). Find the in-memory HTTP handler. Follow the count request and the generation request in `test_follow_up_replays_history`.

**Pass check** · Eight tests pass. The TypeScript compiler reports no errors. No live Claude request was made. Node.js 24 can run these TypeScript files directly, but executing a file alone does not check its types.

### Lab 02 — Authenticate and compare two SDKs · 25 minutes

**Goal** · Make two short calls with the same prompt and model.

1. Check your authorized workspace, billing and spending limit. Create a short-lived, workspace-scoped [developer key](https://platform.claude.com/keys/api-keys) if needed. Keep it private.
2. Load the key into the current shell using the hidden prompt. Turn off any terminal recording or command tracing first.

   **Bash**

   ```bash
   read -r -s -p "Developer API key: " ANTHROPIC_API_KEY
   printf '\n'
   export ANTHROPIC_API_KEY
   ```

   **PowerShell 7.2 or later**

   ```powershell
   $env:ANTHROPIC_API_KEY = Read-Host "Developer API key" -MaskInput
   ```

3. List active models without printing the key. Choose a model suitable for short text, image and PDF requests. Check the price before generating.

   ```sh
   python -c "from anthropic import Anthropic; print([m.id for m in Anthropic(max_retries=0).models.list(lifecycle=['active'])])"
   ```

4. In Bash, run `read -r -p "Model ID: " CLAUDE_MODEL` followed by `export CLAUDE_MODEL`. In PowerShell, run `$env:CLAUDE_MODEL = Read-Host "Model ID"`. Enter the chosen ID.
5. Copy the two complete [first request examples](#4-first-request-in-both-languages) into `first.py` and `first.ts` in your practice directory. Run `python first.py` and `node first.ts`. If the first fails, resolve the error before trying the second.
6. Record the model ID, stop reason and token counts for each response. Compare the facts each answer states.

**Pass check** · Both responses contain text and finish with `end_turn`. Neither answer asserts that the rollback proved the cause. Recheck the evidence if they disagree.

### Lab 03 — Control costs and preserve history · 30 minutes

**Goal** · Compare a count, a rejected input and a two-turn conversation.

1. Read [incident.txt](incident.txt). Predict the elapsed time from rollback to the final measurement.
2. Run `python handoff.py incident.txt --count-only`. Record the estimated input. This sends the evidence for counting and skips generation.
3. Run `python handoff.py incident.txt --input-limit 1`. Look for the input-limit message and a nonzero exit. The count still runs. There should be no draft.
4. Run `python handoff.py incident.txt --follow-up`. Compare the two drafts and the two input estimates. Find where `generate` adds the previous reply and the new question.
5. Calculate the total input and output usage across both turns. Estimate the cost using the selected model’s rates. Keep the estimates separate from reported usage.

**Pass check** · The one-token limit prevents generation. The second turn has the original context and should identify **four minutes** from 10:08 to 10:12 UTC. A different result needs correction.

### Lab 04 — Stream a draft and handle interruption · 25 minutes

**Goal** · Separate a live preview from a completed answer.

1. Run `node handoff.ts incident.txt` and note when the first draft appears.
2. Run `node handoff.ts incident.txt --stream > draft.txt`. Watch the terminal while the preview and diagnostics arrive. Open `draft.txt` after the process finishes.
3. Compare the preview with the file. Inspect `stream.finalMessage()` and `reviewDraft` in [handoff.ts](handoff.ts). Identify which checks happen before standard output receives the draft.
4. To simulate a dropped stream without another API call, create `interrupt.ts` with the following code and run `node interrupt.ts > interrupted.txt`.

   ```typescript
   async function preview() {
     process.stderr.write("Unverified preview\nObserved | Errors rose");
     throw new Error("Simulated connection loss");
   }

   try {
     const final = await preview();
     console.log(final);
   } catch {
     console.error("\nIncomplete. Discard the preview.");
     process.exitCode = 1;
   }
   export {};
   ```

**Pass check** · The successful file contains the draft and no diagnostic lines. The simulated failure exits with an error and leaves `interrupted.txt` empty. This simulation tests output handling only.

### Lab 05 — Check a screenshot and a PDF · 25 minutes

**Goal** · Use additional evidence to revise the handoff.

1. In a blank local document, type `10:15 UTC | checkout | HTTP 5xx rate 3%`. Crop a screenshot to that line and save it as `sample.png`. Export the same one-line document as `sample.pdf`. Review both files for private information and keep each under 1 MiB.
2. Compare the text-only estimate from Lab 03 with counts for the two attachments.

   ```sh
   python handoff.py incident.txt --attach sample.png --count-only
   python handoff.py incident.txt --attach sample.pdf --count-only
   ```

3. Choose one attachment within budget. Run `python handoff.py incident.txt --attach sample.png` or substitute `sample.pdf`. Inspect the draft against both sources.
4. Test a rejected attachment with `python handoff.py incident.txt --attach incident.txt`. The file signature check should stop the request locally.

**Pass check** · A correct revised handoff distinguishes 1% at 10:12 from 3% at 10:15. Flag any missed measurement, unsupported cause or claim of full recovery. The text file must fail the attachment check.

### Lab 06 — Test failures and review the handoff · 25 minutes

**Goal** · Decide whether a draft is safe to pass to the next shift.

1. Run the tests below. They use simulated responses and require no API key. Never generate a burst of live calls to provoke a 429.

   ```sh
   python -m unittest -v test_handoff.HandoffTests.test_throttle_reports_wait
   python -m unittest -v test_handoff.HandoffTests.test_spend_cap_does_not_suggest_retry
   python -m unittest -v test_handoff.HandoffTests.test_incomplete_or_refused_turn_blocks_follow_up
   ```

2. Compare the two 429 cases in [test_handoff.py](test_handoff.py). Identify why one advises waiting seven seconds and the other requires a budget check. Explain why an incomplete response prevents the second turn.
3. In the practice copy, test an empty text response by setting `self.text = ""` in `test_bad_format_withheld` and rerunning the suite. Restore the original fixture afterward.
4. Review your best draft against the time, percentages and uncertainty in the source. Record one example of a claim the format check would accept but a reviewer should reject. If working offline, use the example in Section 11.
5. Save only a sanitized draft and a short test record. Remove the session variables and revoke any temporary key you created for this lab. Close the practice terminal when finished.

   **Bash**

   ```bash
   unset ANTHROPIC_API_KEY CLAUDE_MODEL
   deactivate
   ```

   **PowerShell**

   ```powershell
   Remove-Item Env:ANTHROPIC_API_KEY, Env:CLAUDE_MODEL -ErrorAction SilentlyContinue
   deactivate
   ```

**Pass check** · You can distinguish a throttle from a spending cap, reject an incomplete answer and defend each fact in the handoff. Mark any live steps you skipped as untested.

## Official References

- [Developer key setup](https://platform.claude.com/docs/en/get-api-key) · [API overview](https://platform.claude.com/docs/en/api/overview) · [List models](https://platform.claude.com/docs/en/api/models/list)
- [Create a message](https://platform.claude.com/docs/en/api/messages/create) · [Multi-turn conversations](https://platform.claude.com/docs/en/build-with-claude/working-with-messages) · [Stop reasons](https://platform.claude.com/docs/en/build-with-claude/handling-stop-reasons)
- [Python SDK](https://platform.claude.com/docs/en/cli-sdks-libraries/sdks/python) · [TypeScript SDK](https://platform.claude.com/docs/en/cli-sdks-libraries/sdks/typescript) · [Running TypeScript in Node.js](https://nodejs.org/docs/latest-v24.x/api/typescript.html)
- [Token counting](https://platform.claude.com/docs/en/build-with-claude/token-counting) · [Streaming](https://platform.claude.com/docs/en/build-with-claude/streaming) · [API errors](https://platform.claude.com/docs/en/api/errors) · [Rate limits](https://platform.claude.com/docs/en/api/rate-limits)

[Previous Module](../04-Claude-Code/README.md) | [Course Index](../README.md) | [Next Module](../06-Advanced-API-and-Tool-Use/README.md)
