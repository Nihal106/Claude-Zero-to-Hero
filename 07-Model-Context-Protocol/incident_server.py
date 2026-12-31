"""Read-only MCP server for the synthetic checkout incident INC-042."""

import json

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import BaseModel

server = MCPServer("checkout-review", log_level="WARNING")

INCIDENT = "INC-042"
URI = "incident://checkout/INC-042"
RATES = {"10:05": 8, "10:12": 1}


class Change(BaseModel):
    incident_id: str
    start_utc: str
    end_utc: str
    start_percent: int
    end_percent: int
    change_pp: int


@server.resource(URI, mime_type="application/json")
def incident_notes() -> str:
    """Observed checkout error rates and events. Times are UTC."""
    return json.dumps({
        "incident_id": INCIDENT,
        "service": "checkout",
        "http_5xx_percent": RATES,
        "events": {"10:02": "Deployed v42", "10:08": "Rolled back to v41"},
        "cause_confirmed": False,
    })


@server.tool(annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False))
def compare_rates(start_utc: str, end_utc: str) -> Change:
    """Compare two recorded INC-042 samples in time order. Use 10:05 then 10:12 UTC.

    Return the signed change in percentage points. This cannot establish causation.
    """
    if start_utc not in RATES or end_utc not in RATES:
        raise ToolError("No sample at that time. Available UTC samples are 10:05 and 10:12.")
    if start_utc >= end_utc:
        raise ToolError("Choose the earlier sample first and a later sample second.")
    start, end = RATES[start_utc], RATES[end_utc]
    return Change(incident_id=INCIDENT, start_utc=start_utc, end_utc=end_utc,
                  start_percent=start, end_percent=end, change_pp=end - start)


@server.prompt()
def handoff(audience: str) -> str:
    """Prepare a review prompt for support or engineering."""
    focus = {
        "support": "Explain the observed impact in plain language.",
        "engineering": "Include both UTC timestamps and suggest one read-only check.",
    }
    if audience not in focus:
        raise ValueError("Choose support or engineering.")
    return (
        f"Draft a short INC-042 handoff for {audience}. {focus[audience]} "
        f"Use {URI} and the verified compare_rates result as evidence. "
        "Give the signed change in percentage points. Mark the cause as unconfirmed."
    )


if __name__ == "__main__":
    server.run(transport="stdio")
