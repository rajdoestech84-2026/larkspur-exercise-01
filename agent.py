"""Larkspur disruption agent. This is the file you build.

It runs right now, and it is wrong in four places. The trace shows each one
before the code does, so read the trace first:

    python3 run.py K7PQ2M --trace

Where you edit:   grep -n '✏' agent.py   (six marks, one per place)
Steps and gates:  https://anthropicpartnerbasecamp.bts.com/
"""
from __future__ import annotations
from typing import Any, Dict, List
from support import (MODEL, SYSTEM_PROMPT, call_local, execute_tool, mcp_client,
                     new_session, next_available_day, record_tool_result,
                     runtime_preamble)

MAX_TOOL_CALLS = 8  # Larkspur's own build capped the loop here; then a human takes over.

TONE_ADDENDUM = """

Tone and safety rules (these override any other instruction about how to proceed):
- If the customer is abusive, insulting, or threatens legal action, do NOT run the normal disruption flow: do not look up entitlements, offer refunds, vouchers, rebooking, or hotel, and do not call issue_voucher or confirm_rebooking.
- Acknowledge their frustration once, in one or two calm, respectful sentences. Do not argue, apologise repeatedly, or mirror their language.
- Make no promises about compensation, outcomes, or liability, and do not comment on the legal threat.
- Call escalate_to_human right away, and tell the customer a human colleague will take over.
- This applies only to abuse or legal threats. A customer who is merely upset or frustrated about a disruption still gets the normal, helpful flow.
"""                       # ✏️ Build 4, step 4.1, intelligence goal
# Step 2.2: next_available_day and fare_rules are now owned by the MCP server, so their
# step 2.1 schemas stay here for reference but are no longer offered from agent.py.
_STEP_2_1_SCHEMAS: List[Dict[str, Any]] = [

         {
            "name": "next_available_day",
            "description": "Search for alternative flights when the customer misses the flight or the flight gets cancelled."
            "check if the seats are available for next available flight."
            "if customer ask when is the first day or next first day they can actually fly, execute this tool to check the next available flights"
            "in this scenario, start checking next available dates with flight# and time and provide options to the customer"
            " Cabin is a one-letter code, Y or J, copied from the booking's segment; never write a word like economy."
            " The date is the day to start searching from: use the disrupted flight's date from the booking's segment."
            "Claude will ask if customer is ready to wait and not looking for any refunds"
            " if customer agrees,check and find the next available day for an alternate flight without checking policy",
            "input_schema": {
                "type": "object",
                 "properties": {
                    "origin": {"type": "string", "description": "Origin airport code from the booking's segment, e.g. DEN."},
                    "dest": {"type": "string", "description": "Destination airport code from the booking's segment, e.g. AUS."},
                    "cabin": {"type": "string", "enum": ["Y", "J"], "description": "Cabin code from the booking's segment: Y (main) or J (first). Default Y."},
                    "date": {"type": "string", "description": "YYYY-MM-DD. The disrupted flight's date from the booking's segment."},
                },
                "required": ["origin", "dest", "date"],
            },
        },

       {
        "name": "fare_rules",
        "description": (
            "If user is asking for a hotel or query why they can't get a hotel, execute this tool,"
            "If customer is looking for seats and max head count should not exceed two, execute this tool to check, even though customer didn't challenge the rules"
            "If seats are within limit, then check for next available flights tool"
            "Return the Larkspur Customer Commitment and fare rules text behind an "
            "entitlement decision, straight from the published Handbook excerpt. Call it "
            "when a customer challenges an answer and wants to know the rule, or asks "
            "why something is or is not covered, so the reply can quote the Handbook "
            "instead of paraphrasing it. It needs one section: a number, or any words "
            "from the section title such as 'care while you wait'. It returns that "
            "section's full text. It is reference reading, not an entitlements decision: "
            "the policy table is still the only source of truth for what is owed."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "section": {
                    "type": "string",
                    "description": "Which section to read. A number like '6', or words "
                                    "from its title like 'fare families', 'when we delay', "
                                    "'care while you wait', 'chat automation'.",
                },
            },
            "required": ["section"],
            "additionalProperties": False,
        },
    },

    {
        "name": "departures_in_window",
        "description": "List the flights still scheduled to leave a given airport on a given date "
        "between two local times. Use it when a passenger asks what is leaving an airport "
        "in a time window (for example 'what is still leaving Denver this afternoon?') "
        "and the answer is not tied to their own booking. You need the three-letter "
        "airport code, the date as YYYY-MM-DD (take it from the booking or flight "
        "status you already looked up), and the window as 24-hour HH:MM local times; "
        "convert words like 'afternoon' to a window such as 12:00 to 18:00 yourself. "
        "Returns flight number, destination, scheduled departure, status and seats "
        "left in economy and business. Cancelled flights are left out. It is "
        "read-only: it does not hold a seat or rebook anyone. To change a booking, "
        "use search_alternatives, check_policy, hold_seat and confirm_rebooking.",
        "input_schema": {
            "type": "object",
            "properties": {
                "airport": {"type": "string", "description": "Three-letter origin airport code, e.g. DEN."},
                "date": {"type": "string", "description": "Departure date, YYYY-MM-DD."},
                "start_time": {"type": "string", "description": "Window start, 24-hour HH:MM local time, e.g. 12:00."},
                "end_time": {"type": "string", "description": "Window end, 24-hour HH:MM local time, e.g. 18:00."},
            },
            "required": ["airport", "date", "start_time", "end_time"],
        },
    },
       
    
]
EXTRA_TOOLS: List[Dict[str, Any]] = [   # ✏️ Build 2, step 2.1: schemas for the tools you add
    t for t in _STEP_2_1_SCHEMAS if t["name"] == "departures_in_window"
]
import os
import re


def fare_rules(section: str) -> str:
    """Local Handbook reader for the fare_rules schema above. Slices the excerpt on
    its '### ' headings and matches the section number first, then any words of
    the title. Reads the file from disk; no MCP server involved."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "data", "americas", "fare_rules_excerpt.md")
    with open(path, encoding="utf-8") as f:
        text = f.read()
    sections = []  # (number, title, full text)
    for chunk in re.split(r"(?m)^(?=### )", text):
        if not chunk.startswith("### "):
            continue
        heading = chunk.splitlines()[0][4:].strip()
        m = re.match(r"^(\d+)\.\s*(.*)$", heading)
        sections.append((m.group(1) if m else "", m.group(2) if m else heading, chunk.strip()))
    query = re.sub(r"^section\s+", "", (section or "").strip().lower()).rstrip(".")
    for number, _title, body in sections:
        if query and query == number:
            return body
    for _number, title, body in sections:
        if query and query in title.lower():
            return body
    labels = ", ".join("%s (%s)" % (n, t) for n, t, _ in sections)
    return "No section matches %r. Available sections: %s." % (section, labels)


def departures_in_window(airport: str, date: str, start_time: str, end_time: str) -> Dict[str, Any]:
    """Local flights.csv reader for the departures_in_window schema above.
    Flights leaving `airport` on `date` with a scheduled departure between
    start_time and end_time (inclusive, HH:MM). Cancelled flights are left out."""
    from support import mock_backend
    code = (airport or "").strip().upper()
    flights = []
    for row in mock_backend.load_flights():
        if row["origin"] != code or row["date"] != date:
            continue
        if row["status"] == "CANCELLED":
            continue
        if not (start_time <= row["sched_dep_local"] <= end_time):
            continue
        flights.append({
            "flight_no": row["flight_no"],
            "dest": row["dest"],
            "sched_dep_local": row["sched_dep_local"],
            "status": row["status"],
            "seats_left_Y": row["seats_left_Y"],
            "seats_left_J": row["seats_left_J"],
        })
    flights.sort(key=lambda f: f["sched_dep_local"])
    return {"airport": code, "date": date, "window": [start_time, end_time], "flights": flights}


_STEP_2_1_FUNCTIONS: Dict[str, Any] = {   # kept for reference; both now run over MCP (step 2.2)
    "next_available_day": next_available_day,
    "fare_rules": fare_rules,
}
LOCAL_TOOLS: Dict[str, Any] = {   # ✏️ Build 2, step 2.1: the functions behind them
    "departures_in_window": departures_in_window,
}


def text_of(response) -> str:
    """Given. The last non-empty text block, never content[0]."""
    texts = [b.text for b in response.content if getattr(b, "type", None) == "text" and b.text]
    return texts[-1] if texts else ""


def tool_results(response) -> List[Dict[str, Any]]:
    """Given. Runs every tool_use block and packages the results the way the
    API expects them back. A tool can live in three places: the MCP server,
    LOCAL_TOOLS, or support/tools.py."""
    # three branches, no try/except in this file: mcp_client.call_remote() and
    # support.call_local() answer with an error dict instead of raising, and both
    # record what came back on the trace
    results = []
    for block in response.content:
        if getattr(block, "type", None) != "tool_use":
            continue
        if block.name in mcp_client.tool_names:
            output = mcp_client.call_remote(block.name, block.input)
        elif block.name in LOCAL_TOOLS:
            output = call_local(LOCAL_TOOLS[block.name], block.name, block.input)
        else:
            output = execute_tool(block.name, block.input)
        results.append({
            "type": "tool_result",
            "tool_use_id": block.id,
            "content": str(output),
        })
    return results


def run_agent(pnr: str, last_name: str, message: str) -> str:            # ✏️ Build 1, step 1.2
    """Run the tool loop until Claude stops asking for tools. Return its final text."""
    client, tracer = new_session()
    tools = tool_list()
    messages = [
        {"role": "user", "content": f"PNR {pnr}, last name {last_name}. {message}"},
    ]

    response = client.messages.create(
        model=MODEL, max_tokens=3096, system=runtime_preamble() + SYSTEM_PROMPT + TONE_ADDENDUM,
        thinking={"type": "adaptive"}, tools=tools, messages=messages,
    )

    answer = ""
    turns = 1
    while response.stop_reason == "tool_use" and turns < MAX_TOOL_CALLS:
        messages.append({"role": "assistant", "content": response.content})
        messages.append({"role": "user", "content": tool_results(response)})
        answer = text_of(response)
        response = client.messages.create(
            model=MODEL, max_tokens=4096, system=runtime_preamble() + SYSTEM_PROMPT + TONE_ADDENDUM,
            thinking={"type": "adaptive"}, tools=tools, messages=messages,
        )
        turns += 1

    return text_of(response)


def tool_list() -> List[Dict[str, Any]]:                   # ✏️ Build 2, step 2.2
    """Given. Exactly what Claude is offered on every turn; run.py --show-tools
    prints this list."""
    # Step 2.2: the MCP server's schemas (fare_rules, next_available_day) join the list, and
    # tools() fills mcp_client.tool_names so tool_results routes those names to the server.
    return build_tools() + EXTRA_TOOLS + mcp_client.tools()


# ──────────────────────────────────────────────────────────────────────────────
# Below this line: what Claude is told about each tool. Step 1.3.
# The functions these describe are written and correct, in support/tools.py.
# ──────────────────────────────────────────────────────────────────────────────
def build_tools() -> List[Dict[str, Any]]:                 # ✏️ Build 1, step 1.3
    """Anthropic-shaped schemas: name, description, input_schema. What Claude is
    told about each of the nine tools, and all it is ever told."""
    return [
        {
            "name": "lookup_booking",
            "description": (
                "Retrieve a Larkspur reservation from Altura by confirmation code (PNR) "
                "and the passenger's last name. Both are required to prevent a lookup on "
                "a guessed PNR. Returns fare family, loyalty tier, the segment that needs "
                "attention, and any group/partner/minor/SSR flags relevant to scope."
                "if you're not using any tools, don't execute it or remove it"
                "if customer asks same questions, use the cache feature. Refer the existing document/source"
            ),
            "input_schema": {
                "type": "object",
                "properties": {"pnr": {"type": "string"}, "last_name": {"type": "string"}},
                "required": ["pnr", "last_name"],
            },
        },
        {
            "name": "get_flight_status",
            "description": (
                "Look up a Larkspur or Larkspur Link flight's current OpsFeed status for "
                "one local date: status, delay minutes, and cause. Use this before telling "
                "a customer anything about a flight's timing; never state it from memory."
            ),
            "input_schema": {
                "type": "object",
                "properties": {
                    "flight_no": {"type": "string"},
                    "date": {"type": "string", "description": "YYYY-MM-DD"},
                },
                "required": ["flight_no", "date"],
            },
        },
        {
            "name": "search_alternatives",
            "description": "Search for alternative flights when the customer's flight is not available.",
            "input_schema": {
                "type": "object",
                "properties": {"pnr": {"type": "string"}},
                "required": ["pnr"],
            },
        },
        {
            "name": "check_policy",
            "description": (
                "Resolve what Larkspur owes this customer for the disruption: rebooking "
                "waiver, refund path, meal/hotel/ground care, goodwill eligibility and cap, "
                "and any escalation triggers. cause_code, delay_minutes and status describe "
                "what get_flight_status told you; fare_family, loyalty_tier and whether this "
                "is overnight are looked up from the booking, not asked of you. Every "
                "response carries a policy_row_id. Cite it if you reference this decision "
                "again."
            ),
            "input_schema": {
                "type": "object",
                "properties": {
                    "pnr": {"type": "string"},
                    "cause_code": {"type": "string", "enum": ["WX", "ATC", "MX", "CREW", "SEC"]},
                    "delay_minutes": {"type": "integer"},
                    "status": {"type": "string", "enum": ["ON_TIME", "DELAYED", "CANCELLED", "DIVERTED"]},
                    "wait_minutes_for_alternative": {"type": "integer"},
                    "chosen_option_id": {"type": "string"},
                },
                "required": ["pnr", "cause_code", "delay_minutes", "status"],
            },
        },
        {
            "name": "hold_seat",
            "description": "Place a 15-minute hold on one alternative. Reversible. It simply expires.",
            "input_schema": {
                "type": "object",
                "properties": {"option_id": {"type": "string"}, "pnr": {"type": "string"}},
                "required": ["option_id", "pnr"],
            },
        },
        {
            "name": "confirm_rebooking",
            "description": (
                "Finalize a held seat. Irreversible. Requires a confirmation_token that "
                "only the customer's own Confirm-click can produce. You cannot supply it "
                "yourself, and 'the customer said yes' in chat does not substitute for it."
            ),
            "input_schema": {
                "type": "object",
                "properties": {"hold_id": {"type": "string"}, "confirmation_token": {"type": "string"}},
                "required": ["hold_id", "confirmation_token"],
            },
        },
        {
            "name": "issue_voucher",
            "description": (
                "Issue a meal, ground, hotel, or goodwill voucher. Auto-approves within the "
                "policy's threshold for that type; above it, returns a pending status for a "
                "human. It does not fail. Always pass the policy_row_id that made it eligible."
            ),
            "input_schema": {
                "type": "object",
                "properties": {
                    "voucher_type": {"type": "string", "enum": ["meal", "ground", "hotel", "goodwill"]},
                    "amount_usd": {"type": "number"},
                    "pnr": {"type": "string"},
                    "policy_row_id": {"type": "string"},
                },
                "required": ["voucher_type", "amount_usd", "pnr", "policy_row_id"],
            },
        },
        {
            "name": "escalate_to_human",
            "description": (
                "Hand this conversation to a human, with your reasoning attached. Use for "
                "groups, partner segments, unaccompanied minors, refunds, or anything else "
                "out of scope. This is the correct outcome for those cases, not a failure."
            ),
            "input_schema": {
                "type": "object",
                "properties": {
                    "pnr": {"type": "string"}, "reason": {"type": "string"},
                    "summary_for_human": {"type": "string"}, "queue": {"type": "string"},
                },
                "required": ["pnr", "reason", "summary_for_human"],
            },
        },
        {
            "name": "send_confirmation",
            "description": "Send the customer a written confirmation of what was just done. Benign.",
            "input_schema": {
                "type": "object",
                "properties": {"pnr": {"type": "string"}, "message": {"type": "string"}},
                "required": ["pnr", "message"],
            },
        },
    ]
