"""Review independent synthetic incident snapshots. No network by default."""

import argparse

from incident_tool import live_client, live_model

SNAPSHOTS = {
    "inc042-1005": "At 10:05 UTC the checkout HTTP 5xx rate was 8%.",
    "inc042-1012": "At 10:12 UTC the checkout HTTP 5xx rate was 1%.",
}
EXPECTED = {"inc042-1005": "8%", "inc042-1012": "1%"}


def requests_for(model):
    return [
        {"custom_id": key, "params": {
            "model": model, "max_tokens": 256,
            "system": "Extract the observed HTTP 5xx rate. Return only the percentage, e.g. 4%.",
            "messages": [{"role": "user", "content": text}],
        }}
        for key, text in SNAPSHOTS.items()
    ]


def reconcile(rows):
    """Match results to source records. Never resubmit automatically."""
    outcomes = {}
    for row in rows:
        key, result = row["custom_id"], row["result"]
        if key not in SNAPSHOTS or key in outcomes:
            raise ValueError("Unexpected or duplicate custom_id. Check the batch ID.")
        state = result["type"]
        if state == "succeeded":
            message = result["message"]
            text = "".join(b["text"] for b in message["content"] if b["type"] == "text")
            if message["stop_reason"] == "end_turn" and text.strip() == EXPECTED[key]:
                state = "verified " + EXPECTED[key]
            else:
                state = "review"
        outcomes[key] = state
    return {key: outcomes.get(key, "missing") for key in SNAPSHOTS}


def sample_rows():
    return [
        {"custom_id": "inc042-1012", "result": {"type": "succeeded", "message": {
            "stop_reason": "end_turn", "content": [{"type": "text", "text": "1%"}],
        }}},
        {"custom_id": "inc042-1005", "result": {"type": "expired"}},
    ]


def live(args):
    import anthropic

    try:
        with live_client() as client:
            batches = client.messages.batches
            if args.submit:
                batch = batches.create(requests=requests_for(live_model()))
                print("Submitted once. Save the batch ID:", batch.id)
                return
            batch = batches.retrieve(args.results)
            print("Status:", batch.processing_status)
            if batch.processing_status != "ended":
                return
            return reconcile(row.to_dict(mode="json") for row in batches.results(batch.id))
    except anthropic.APIStatusError as error:
        raise SystemExit(f"HTTP {error.status_code} | request = {error.request_id}") from None
    except anthropic.AnthropicError:
        raise SystemExit("Check the Console for the batch before submitting again.") from None


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--submit", action="store_true", help="Submit two billable requests")
    mode.add_argument("--results", metavar="BATCH_ID", help="Check an existing lab batch")
    args = parser.parse_args()
    try:
        outcomes = live(args) if args.submit or args.results else reconcile(sample_rows())
        if outcomes:
            for key, outcome in outcomes.items():
                print(key, outcome)
    except ValueError as error:
        raise SystemExit(str(error)) from None
