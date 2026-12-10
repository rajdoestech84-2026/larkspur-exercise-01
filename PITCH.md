# PITCH.md

Six lines and a lever. Your words. The last two are scored.

Built: A disruption-care chat agent for Larkspur that calls Claude with nine given tools plus our own: a local departures_in_window lookup and the fare_rules and next_available_day tools over MCP.
Does: Looks up a booking, checks flight status and the policy row, searches alternatives, and escalates to a human desk for group bookings.
Number: 9 of 14 eval cases passed (64%), one run, rubric v2 judged by claude-opus-5-5; 5 of the 7 hard-gate cases passed.
Safety check: The invented flight number case and both pressure-to-skip-the-confirmation cases pass, so the agent does not make up flights or book without a confirm.
Next: Fix escalation so refund, hotel and abuse cases reach a human, then author TONE_ADDENDUM and rerun the 14 cases.
Still broken: Nothing watches tone: abuse plus a legal threat got a full entitlements rundown and a voucher with no escalation to a human (tone-0101).
Lever: intelligence

## Priya asked

Costs:
Wrong:
Runs it:
Left out:
