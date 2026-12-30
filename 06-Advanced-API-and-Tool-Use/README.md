# 06. Advanced API and Tool Use

[Previous Module](../05-Claude-API-and-SDK/README.md) | [Course Index](../README.md) | [Next Module](../07-Model-Context-Protocol/README.md)

## Overview

In [Module 05](../05-Claude-API-and-SDK/README.md), Claude drafted a handoff for a checkout incident. The next shift has two questions. How much did the error rate change? Did the rollback fix the underlying problem?

The [incident notes](../05-Claude-API-and-SDK/incident.txt) give us three measurements. The HTTP 5xx rate rose from 1% to 8% and later returned to 1%. A calculator can verify the changes of **+7 and −7 percentage points**. The measurements alone cannot establish why the error rate fell.

You will build a workflow where Claude requests calculations, Python checks and runs them, and the application verifies the final JSON report. You will also learn when to use prompt caching, adaptive thinking and asynchronous batches.

**Level** · Intermediate to advanced

**Study time** · 4–5 hours, including six labs totaling 2 hours 15 minutes

**Prerequisites** · Module 05, Python 3.12, JSON objects and basic functions

All six labs have an offline path using the Python standard library. Optional live exercises use the direct Claude API and can incur charges. The examples use synthetic measurements and have no access to a deployment system.

## Learning Outcomes

- Define a client tool with a narrow purpose and a JSON input schema.
- Match multiple calls to their results and recover from an invalid argument.
- Stop a loop before it runs out of budget or acts on a partial response.
- Verify a structured answer against evidence and tool results.
- Interpret cache usage, compare effort settings and reconcile a partially successful batch.

## 1. Decide what belongs in a tool

A **tool** is an operation that Claude can request through a defined interface. For a client tool, Claude supplies the name and arguments. Your application decides whether to execute it.

| Task | Best place to handle it | Reason |
|---|---|---|
| Extract the relevant rates from a handoff | Claude | The wording and layout may vary |
| Subtract one rate from another | Python function | The same inputs must give the same signed result |
| Decide if an operation is permitted | Application policy | Access depends on the caller and operation |
| Confirm a root cause | Incident reviewer | A sequence of events is insufficient evidence |

If both numbers are already available in reliable database columns, call the function directly. A model becomes useful when someone asks a question in natural language or provides messy notes. We use a small calculation here so that every step is easy to audit.

### Client tools and server tools

- A **client tool** runs in your application. Examples include a local calculator and an authorized inventory lookup. The application owns validation, credentials, timeouts and error handling.
- A **server tool** runs on Anthropic’s infrastructure. Examples include supported web search and web fetch tools. The API handles their execution and reports the corresponding blocks. Review any additional usage charges and data access before enabling them.

This lesson uses a synchronous client tool. The [official tool guide](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview) also covers server tools and mixed workflows.

## 2. Define a precise tool contract

The calculator receives two whole percentages and returns the signed difference in percentage points. Enter 8 for 8%. The unit matters. From 1% to 8%, the **change in percentage points** is 8 − 1 = 7. The **relative increase** is (8 − 1) ÷ 1 × 100 = 700%.

The following definition is an entry in the request’s `tools` array.

```json
{
  "name": "change_pp",
  "description": "Calculate end minus start in percentage points. Supply two observed whole percentages from 0 to 100 in time order.",
  "strict": true,
  "input_schema": {
    "type": "object",
    "properties": {
      "start": {"type": "integer"},
      "end": {"type": "integer"}
    },
    "required": ["start", "end"],
    "additionalProperties": false
  }
}
```

Each part prevents a different mistake.

- **Name and description** help Claude choose the operation, understand the units and order the arguments.
- **Required fields** ensure both operands are present. `additionalProperties: false` closes the object to extra keys.
- **Strict tool use** constrains generated calls to the declared schema on supported models. Local code must still check ranges, evidence, permission and business rules. The service supports a subset of JSON Schema.
- **Runtime validation** rejects invalid inputs regardless of their source. In Python, `bool` is a subclass of `int`. The calculator uses `type(value) is int` so `True` cannot silently become 1%.

For example, `{"start": 1, "end": 9}` fits this schema and both values are in range. It still fails the evidence check because the incident never recorded 9%.

## 3. Choose when Claude may call a tool

| `tool_choice` | Behavior | When to use it |
|---|---|---|
| `{"type": "auto"}` | Claude decides whether to call a tool | Default choice when tools are available |
| `{"type": "none"}` | No tool calls | A turn reserved for an explanation |
| `{"type": "any"}` | Require an available tool | Only when supported and a call is necessary |
| `{"type": "tool", "name": "change_pp"}` | Require the named tool | A specific operation on a compatible model |

Support for forced calls varies by model and thinking mode. Check [tool choice compatibility](https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools). Forcing a call on every turn can prevent the model from returning a final report.

The sample uses `auto` and checks that both required calculations succeeded. If Claude skips one, the application withholds the report. For a mandatory operation with known inputs, the application can run it directly before asking Claude for a summary.

## 4. Follow a complete tool round trip

A tool call is a request for work. The application is responsible for returning the result.

```mermaid
flowchart TD
    A["Send notes and tool definitions"] --> B{"Why did the response stop?"}
    B -->|tool_use| C{"IDs and budget valid?"}
    C -->|Yes| D["Validate arguments and run allowed calls"]
    D --> E["Return all results in one user turn"]
    E --> B
    C -->|No| F["Stop and report the issue"]
    B -->|end_turn| G["Verify the report against evidence"]
    B -->|Other| F
```

### First response from Claude

The following shortened example shows two independent calculations in one assistant message. A live response will use different IDs.

```json
{
  "stop_reason": "tool_use",
  "content": [
    {"type": "tool_use", "id": "rise", "name": "change_pp", "input": {"start": 1, "end": 8}},
    {"type": "tool_use", "id": "fall", "name": "change_pp", "input": {"start": 8, "end": 1}}
  ]
}
```

Read every block. A response can also contain text or thinking blocks. For the next request, append the complete assistant content unchanged to the conversation. Keep the earlier user message and tool definitions.

### Next message from the application

After validating and executing both calls, append one `user` message immediately after the assistant message.

```json
{
  "role": "user",
  "content": [
    {"type": "tool_result", "tool_use_id": "rise", "content": "{\"delta_pp\": 7}"},
    {"type": "tool_result", "tool_use_id": "fall", "content": "{\"delta_pp\": -7}"}
  ]
}
```

The **call ID** identifies a particular invocation. Both calls use the same name, so matching by name would lose the distinction. In this synchronous workflow, put one result per call at the start of the next user message, before any optional text.

The two calls can share a turn because the input values are already known. The sample runs them sequentially in Python. For independent network lookups, consider bounded concurrency. If the second operation needs the first result, wait for that result before requesting the next operation.

### When one call fails

Suppose the second call supplies `101`. Return the successful first result and an error block for the second call in the same user turn.

```json
{
  "type": "tool_result",
  "tool_use_id": "fall",
  "is_error": true,
  "content": "Use whole percentages from 0 to 100."
}
```

The model can make a corrected call with a new ID. Keep errors brief and omit credentials, raw stack traces and private records. A missing ID or repeated ID prevents reliable matching. The sample stops before executing that group.

## 5. Bound the loop and protect the application

The [calculator application](incident_tool.py) limits each run to **three model requests**, **four tool calls in total** and **1,024 output tokens per request**. These are teaching limits. They leave room for one correction and a final answer. The last allowed request must finish the report. A further tool request is rejected before execution.

| Response state | Decision |
|---|---|
| `tool_use` | Check IDs and remaining budget, validate inputs, then return results |
| `end_turn` | Verify the answer, including evidence of both calculations |
| `max_tokens` or `model_context_window_exceeded` | Withhold the answer. Never execute a partial tool input |
| `refusal` or `schema_enforcement_failed` | Stop and discard the unusable result |
| `pause_turn` | A server-side loop paused. In a supported server workflow, preserve the assistant content and continue within a separate limit. This client-only example stops |
| Network failure or HTTP error | Follow [Module 05](../05-Claude-API-and-SDK/README.md) and check which operations already completed |

When streaming, JSON fragments can arrive across several events. Wait for a complete response and check the stop reason before dispatching anything. An SDK tool runner can automate parts of the exchange. A manual loop makes the validation and stopping decisions visible.

**Before allowing writes**, check the caller’s permissions outside the prompt, display the exact proposed change and require appropriate approval. Use a persistent operation identifier to prevent duplicate side effects when retrying. A model-generated tool ID links messages within a conversation. It cannot provide that guarantee across retries.

## 6. Verify the final structured output

There are two separate contracts. The tool’s `input_schema` governs the arguments sent to Python. The request’s `output_config.format` governs the final answer your application expects from Claude.

```json
{
  "output_config": {
    "format": {
      "type": "json_schema",
      "schema": {
        "type": "object",
        "properties": {
          "to_peak_pp": {"type": "integer"},
          "after_rollback_pp": {"type": "integer"},
          "cause_confirmed": {"type": "boolean"}
        },
        "required": ["to_peak_pp", "after_rollback_pp", "cause_confirmed"],
        "additionalProperties": false
      }
    }
  }
}
```

A correct response for this incident contains the following JSON in its text block.

```json
{"to_peak_pp": 7, "after_rollback_pp": -7, "cause_confirmed": false}
```

A positive 7 in the second field would also satisfy the schema. It would reverse the meaning of the recovery. The `verify` function checks the numbers against both tool results and checks the cause status against the known incident record. The expected cause status is specific to this exercise.

The raw JSON example makes the checks visible. For typed applications, the SDKs also support `client.messages.parse()` with Pydantic in Python and Zod helpers in TypeScript. Always inspect the completion state before accepting parsed output.

## 7. Prompt caching and cost

Suppose every incident review uses the same tool definitions and a long operations handbook. Prompt caching can reuse the work of processing that repeated prefix. Claude still generates a new answer for each request.

The API processes `tools` first, then `system`, then `messages`. Put stable material first and the changing ticket or timestamp afterward. A change near the start can prevent reuse of everything that follows.

- **Automatic caching** uses a top-level `cache_control` field and advances the breakpoint as the conversation grows.
- **Explicit caching** marks a particular block. The `--cache` option marks the system text so the incident notes can vary.

```python
system = [{
    "type": "text",
    "text": "Use the approved incident handbook for this workspace.",
    "cache_control": {"type": "ephemeral"}
}]
```

The default lifetime is five minutes. A one-hour option is available at a different write price. Minimum cacheable length varies by model. Our short example will often be below the minimum, so enabling the option alone cannot demonstrate savings.

| Usage field | How to read it |
|---|---|
| `input_tokens` | Input processed outside the cache |
| `cache_creation_input_tokens` | Tokens written to the cache |
| `cache_read_input_tokens` | Tokens reused from the cache |
| `output_tokens` | Tokens generated in the response |

Add the first three fields to find the total input processed for a request. Price the three categories separately. To judge savings, compare repeated requests with the same model, prefix, workload and output settings.

**Worked example** · Assume a 6,000-token prefix, a write multiplier of 1.25 and a read multiplier of 0.1. For three requests with one write and two hits, the prefix costs the equivalent of 6,000 × (1.25 + 0.1 + 0.1) = 8,700 ordinary input tokens. Without caching it costs 18,000. This illustration excludes changing input and output. Check [current pricing](https://platform.claude.com/docs/en/about-claude/pricing) for the selected model.

## 8. Adaptive thinking and effort

Adaptive thinking lets a compatible model decide how much reasoning a request needs. The `effort` setting affects how much work the model tends to spend on the response, including tool use. It is a preference. The output limit still applies.

```json
{
  "thinking": {"type": "adaptive"},
  "output_config": {"effort": "medium"}
}
```

Merge `effort` into the same `output_config` object as `format`. Replacing the object would remove the final JSON schema. Adaptive thinking uses no manual `budget_tokens` setting.

For a routine extraction, test whether lower effort preserves accuracy. For a difficult comparison, test whether greater effort reduces errors enough to justify its latency and cost. Keep the model, evidence and success criteria fixed. Measure acceptance rate, tool calls, time and reported usage over multiple runs. A single faster response proves little.

When continuing a tool conversation, preserve the assistant blocks exactly as received, including any thinking blocks. An application must work whether they are present or absent. Evaluate the observable result against evidence.

## 9. Message Batches

Use the Message Batches API when many **independent** requests can finish later. In the checkout example, the two snapshots can be extracted separately. A tool result that depends on an earlier model response must wait for that response.

| Need | Suitable approach |
|---|---|
| One user waiting for a handoff | A regular or streaming Messages request |
| Several calculations requested in the same response | Client tool calls with matching results |
| Overnight processing of independent incident records | Message Batches API |

The [batch example](batch_review.py) submits two synthetic records only when you explicitly use `--submit`. The lifecycle has four steps.

1. Set a unique `custom_id` for each input and place its Messages request in `params`. Keep a local record of the intended IDs.
2. Submit once with `client.messages.batches.create(requests=...)`. Save the returned batch ID. If submission times out, check the Console before resubmitting.
3. Check `client.messages.batches.retrieve(batch_id)` at intervals. When `processing_status` is `ended`, read the results with `client.messages.batches.results(batch_id)`.
4. Match rows by `custom_id`. Results may arrive out of order. Check each status, stop reason and extracted value.

| Result | What to do |
|---|---|
| `succeeded` | Verify the message before storing it. A truncated response can still be a successful API request |
| `errored` | Inspect the error and correct invalid input before considering a retry |
| `expired` | Identify unfinished work and decide whether it is still needed |
| `canceled` | Respect the cancellation and confirm whether to resubmit |
| Duplicate, unexpected or missing ID | Investigate the mismatch before downstream work continues |

Batch pricing can reduce costs for eligible workloads. Allow for asynchronous completion and check the current [batch limits and retention period](https://platform.claude.com/docs/en/build-with-claude/batch-processing). Streaming is unavailable inside a batch. A completed batch can contain failures.

## 10. Troubleshooting

| Symptom | Check first |
|---|---|
| HTTP 400 after a tool call | Match every call ID. Place all result blocks first in the next user message and preserve the previous assistant content |
| HTTP 400 when enabling a feature | Check the selected model, supported schema keywords, effort level and tool-choice compatibility |
| Claude repeats the same operation | Check whether it received the result, whether a tool was forced and how many requests remain |
| Correct JSON with an incorrect number | Check the time order, units, sign and source measurements |
| Cache reads stay at zero | Check minimum prefix length, exact prefix equality, expiry and whether the first write completed |
| A batch looks incomplete | Compare the saved IDs with returned rows and inspect each result status |

## Knowledge Check

1. Why does a strict input schema still permit a fictitious 9% measurement?
2. How do you distinguish two calls to the same tool in one response?
3. What should happen when only one of those calls fails?
4. Can a cache hit prove that Claude repeated the previous answer?
5. Why might a `succeeded` batch item still require review?

<details>
<summary>Check your answers</summary>

1. A valid integer can conflict with the evidence. The application must check the source.
2. Match each call’s `id` to its result’s `tool_use_id`.
3. Send one result per call in the next user turn. Mark the failed result with `is_error: true`.
4. No. Caching reuses prefix processing. The current answer is generated separately.
5. The response may have stopped early, used the wrong record or extracted an incorrect value.

</details>

---

## Hands-On Labs

Use [incident_tool.py](incident_tool.py), [batch_review.py](batch_review.py) and [test_module.py](test_module.py) from this folder. Keep them together. The default commands simulate model and batch responses locally. The calculator, validators and tests actually run.

If `python` on your system does not select Python 3.12, use `python3.12` on macOS or Linux, or `py -3.12` on Windows. Complete the offline steps first.

### Lab 01 — Trace a complete tool exchange · 20 minutes

1. Download the repository or update your existing checkout. Open a terminal at the repository root.
2. Enter the module directory and run the demo.

   ```sh
   cd 06-Advanced-API-and-Tool-Use
   python --version
   python incident_tool.py
   ```

3. Find the two tool IDs in the trace. Match `rise` to the 1% → 8% interval and `fall` to 8% → 1%.
4. Open `run` in the calculator. Identify where it saves the assistant blocks and where it appends the user’s results.
5. Run `python incident_tool.py > report.json` in a practice copy. Open the file and compare it with the trace still visible in the terminal.

**Pass check** · The simulation uses two model turns and two calculator calls. The report contains `7`, `-7` and `false`. The diagnostic trace stays out of the JSON file.

### Lab 02 — Validate a tool before running it · 20 minutes

1. Read `change_pp` and `dispatch`. Identify the difference between checking a numeric range and checking the recorded measurements.
2. Run the following commands from the module folder.

   ```sh
   python -c "from incident_tool import change_pp; print(change_pp({'start': 8, 'end': 1}))"
   python -m unittest -v test_module.ToolTests.test_invalid_input_becomes_error_result
   python -m unittest -v test_module.ToolTests.test_unknown_tool
   ```

3. Inspect the inputs used by `test_invalid_input_becomes_error_result`. Explain why `True`, `"1"`, `101` and the invented rate `9` are rejected.
4. In a practice copy, add `{"start": 8, "end": 8}` to that test’s invalid cases. Rerun the test. The arithmetic is possible, but the incident has no such consecutive pair.

**Pass check** · The direct calculation prints `-7`. Rejected calls produce an error result with the original ID and leave the verified measurements unchanged.

### Lab 03 — Recover one failed call and stop a loop · 25 minutes

1. Run the following focused tests.

   ```sh
   python -m unittest -v test_module.ToolTests.test_parallel_ids_and_history
   python -m unittest -v test_module.ToolTests.test_recover_one_bad_call
   python -m unittest -v test_module.ToolTests.test_request_limit
   python -m unittest -v test_module.ToolTests.test_tool_limit
   ```

2. Trace `test_recover_one_bad_call`. The first turn returns one valid call and one invalid call. The next turn corrects only the failed calculation. The third turn supplies the final report.
3. Compare the two limit tests. One repeats requests over time, while the other puts five calls into one response.
4. Run `python -m unittest -v test_module.ToolTests.test_stop_reasons_prevent_execution` and find the assertion that proves no function ran for truncated input.

**Pass check** · Explain why a request cap alone would allow too many calls in one turn. Confirm that the program rejects the entire oversized group before executing any member.

### Lab 04 — Check structured output against evidence · 20 minutes

1. Run `python -m unittest -v test_module.ToolTests.test_unreliable_report`. Identify the syntactically valid response that gives the recovery the wrong sign.
2. Run `python -m unittest -v test_module.ToolTests.test_no_answer_without_evidence`. Read `verify` to see why a plausible answer without tool results is withheld.
3. In a practice copy of `incident_tool.py`, change the simulated final `after_rollback_pp` in `demo` from `-7` to `7`. Keep `verify` unchanged.
4. Run `python incident_tool.py`. Review the failure, restore `-7` and run again.

**Pass check** · The altered answer is withheld, even though its fields and data types are valid. The restored demo succeeds.

### Lab 05 — Measure cache reuse and compare effort · 30 minutes

1. Run `python -m unittest -v test_module.ToolTests.test_optional_parameters`. Inspect the request object in the test to find the cache breakpoint, adaptive thinking setting and response format.
2. Use the illustrative records below to calculate total input tokens for each request. Determine which request reused the handbook.

   | Request | Uncached input | Cache write | Cache read | Output |
   |---|---:|---:|---:|---:|
   | First ticket | 120 | 6,000 | 0 | 90 |
   | Second ticket | 150 | 0 | 6,000 | 110 |
   | Different prefix | 150 | 6,000 | 0 | 95 |

3. Compare two hypothetical runs on 20 identical tasks. Low effort produced 17 accepted reports in 40 seconds. Medium effort produced 19 in 65 seconds. Which meets a requirement of at least 90% acceptance? What additional usage data would you need to compare cost?
4. Optionally run the live comparison below. If you stay offline, label your results as calculations from sample data.

<details>
<summary>Optional live setup and comparison</summary>

Use the activated Module 05 virtual environment or install the same SDK in a separate practice environment with `python -m pip install "anthropic==2.25.0"`. Follow [Module 05’s authentication lab](../05-Claude-API-and-SDK/README.md#lab-02--authenticate-and-compare-two-sdks--25-minutes) to set `ANTHROPIC_API_KEY` and `CLAUDE_MODEL` privately. Choose an active model supporting strict tool use, structured output and the settings you plan to test. Check workspace limits and pricing first.

Each command below can send up to three billable Messages requests. Start with one baseline. Check its result and usage before continuing. Run the cache command twice in quick succession to compare the counters. The example prefix is intentionally short, so zero cache hits are possible.

```sh
python incident_tool.py --live
python incident_tool.py --live --cache
python incident_tool.py --live --cache
python incident_tool.py --live --effort low
python incident_tool.py --live --effort medium
```

For each run, record acceptance, total time, calls and token usage across all turns. Compare the two effort runs with the same cache setting. If the model skips a tool, the report is withheld. Record that as a failed check. Avoid repeated attempts to force a particular result.

</details>

**Pass check** · Total input is 6,120, 6,150 and 6,150 tokens. Only the second ticket shows a cache read. Medium effort reached 95% acceptance, compared with 85% for low effort. Compare input and output charges, including cache categories, before deciding which configuration to keep.

### Lab 06 — Reconcile out-of-order batch results · 20 minutes

1. Run `python batch_review.py`. Compare the printed order with `sample_rows` in the code.
2. Find the matching source text for each `custom_id`. Identify the record that needs review before any resubmission.
3. Run `python -m unittest -v test_module.BatchTests`. Check how the program handles missing IDs, duplicates, incomplete successful messages and partial failures.
4. If you have authorized API access and want to test a live batch, use the optional steps below. Otherwise, finish with the local simulation.
5. Run `python -m unittest -v test_module` to verify the complete module. Remove any temporary session credentials using [Module 05’s cleanup instructions](../05-Claude-API-and-SDK/README.md#lab-06--test-failures-and-review-the-handoff--25-minutes) and revoke temporary keys you created.

<details>
<summary>Optional live batch</summary>

Reuse the setup in Lab 05 and confirm batch support. Run `python batch_review.py --submit` **once**. This submits two requests that may incur charges. Save the printed batch ID.

Run `python batch_review.py --results BATCH_ID` with the actual ID. If the batch is still processing, wait before checking the same ID again. Do not submit a replacement while waiting. When processing ends, verify 8% for `inc042-1005` and 1% for `inc042-1012`. Live completion time is outside the lab estimate.

</details>

**Pass check** · The offline simulation reports `inc042-1005 expired` and `inc042-1012 verified 1%`. Preserve the verified result. Only the expired record is a candidate for another request. All 16 offline tests should pass.

## Official References

- [Define tools](https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools) · [Handle tool calls](https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls) · [Strict tool use](https://platform.claude.com/docs/en/agents-and-tools/tool-use/strict-tool-use)
- [Structured outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) · [Stop reasons](https://platform.claude.com/docs/en/build-with-claude/handling-stop-reasons)
- [Prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) · [Adaptive thinking](https://platform.claude.com/docs/en/build-with-claude/thinking/adaptive) · [Effort](https://platform.claude.com/docs/en/build-with-claude/effort)
- [Message Batches](https://platform.claude.com/docs/en/build-with-claude/batch-processing) · [Python SDK](https://platform.claude.com/docs/en/cli-sdks-libraries/sdks/python)

In [Module 07](../07-Model-Context-Protocol/README.md), you will explore how the Model Context Protocol connects applications to tools provided by separate servers.

[Previous Module](../05-Claude-API-and-SDK/README.md) | [Course Index](../README.md) | [Next Module](../07-Model-Context-Protocol/README.md)
