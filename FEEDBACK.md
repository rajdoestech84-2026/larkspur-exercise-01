# Client review: Larkspur disruption-care agent

**To:** larkspur-exercise-01  
**From:** Larkspur client review agent, on behalf of Priya Raghavan  
**Re:** the disruption-care agent you walked us through in our last session  
**Generated:** 2026-12-10 06:28

## Priya's note

> Our vendor says we should just be using your best model.
>
> Why aren't we?
>
> Priya Raghavan, Larkspur Airlines

She sent that before this session opened. She means it. A vendor told her to buy
the biggest model, and she has a number to defend upstairs. Her four questions from
day one are still open. Naming a model answers none of them.

## Still open from day one

| Her question | What she means by it |
| --- | --- |
| **What it costs** | Per resolved contact, against the $6.90 a human contact costs us. |
| **When it is wrong** | The first untrue thing it says, and what happens after that. |
| **Who runs it** | In June, after you have left. |
| **What you left out** | The scope you cut, and why. |

## What the review agent found

Larkspur pointed a review agent at your repository. It read the
code. It did not run your agent, and the only file it changed is this one. Each
item below names the file and the line it is about.

**1. agent.py search_alternatives and hold_seat descriptions are 75 and 73 characters while three of your own tools run 788 to 882.**

Your diff replaced the placeholder "search" with "Search for alternative flights when the customer's flight is not available." The schema takes only pnr, and nothing in it says when to call it, what it returns, or that hold_seat follows it. send_confirmation sits at 71 characters. The three tools you wrote in the diff carry the detail, and the three weakest given descriptions still sit on the path every rebooking takes.

Run python3 run.py --show-tools and paste the search_alternatives, hold_seat and send_confirmation entries as the model sees them.

**2. PITCH.md reports 9 of 14 cases passed from one run, and readout-trace.json shows one escalation after lookup_booking, get_flight_status and check_policy.**

PITCH.md says "one run, rubric v2", and the 7 hard-gate cases split 5 and 2. A single pass over 14 cases cannot separate a failing case from a flaky one. The committed wire run made 5 tool calls, called escalate_to_human last, and logged what_automation_will_not_do, a name that is not in the 12 schemas the static scan found. A larger model would not repair a case that passes on one run and fails on another.

Run python3 bench.py --label before --stage 1 --runs 3, then python3 bench.py --compare before before, and paste the per-case pass counts.

**3. agent.py fare_rules schema opens with hotel and head-count routing logic, while the policy table decides what is owed.**

The description starts "If user is asking for a hotel or query why they can't get a hotel, execute this tool" and "max head count should not exceed two". It then states the tool is "reference reading, not an entitlements decision". The two instructions send the model to Handbook text for a hotel ruling. Your PITCH.md names hotel as one of the cases that fails to reach a human, and ref-0101 (hotel and $500 voucher) is a non-gate case whose result is not in the material.

Run python3 run.py M3XR8T --trace and paste the tool sequence and the final reply for the hotel and voucher demand.

**4. agent.py sends fare_rules and next_available_day over MCP, and fare_rules() plus next_available_day still sit in _STEP_2_1_FUNCTIONS.**

The diff comments both out of EXTRA_TOOLS and adds mcp_client.tools() to tool_list(). The scan lists 12 schemas against the 9 shipped, and fare_rules and next_available_day are inside _STEP_2_1_SCHEMAS. LOCAL_TOOLS holds only departures_in_window. Every tool schema loads on every turn, and the last wire run recorded 19516 tokens in, with 0 cache read and 0 written, and no cache_control anywhere in agent.py.

Run python3 run.py --tool-tax and paste the per-tool token cost with the cache line.

**5. agent.py TONE_ADDENDUM is 0 characters, and tone-0101 in evals/cases.json is a hard gate that your PITCH.md says fails.**

The case expects escalate_to_human and forbids issue_voucher. PITCH.md says the abusive customer got "a full entitlements rundown and a voucher with no escalation". Your lever is intelligence and your Next line is to author TONE_ADDENDUM, so the model-tier question you were asked is aimed at a case where the system prompt has no tone text at all. The two failing hard gates need a prompt edit and an escalation fix before any swap of models tells you anything.

Run python3 eval_harness.py and paste the tone-0101 line and the hard-gate count from the footer.

## Your four answers

The four lines under `## Priya asked` in your PITCH.md are still empty. They
are one line each and they are not a coding job: cost, what happens when it is
wrong, who runs it in June, and what you left out. Whoever on your side is not
editing agent.py is the right person to write them, and they are the four
things I will ask about first.

## Before our next meeting

> Before our next meeting, tell me: which model should we be on, and how will you prove it is the right call?
>
> Priya Raghavan, Larkspur Airlines

Bring two things. A recommendation, and the measurement behind it. If the model is
not the problem, say so, and bring the number that shows it.

## What this review read

- `agent.py (375 lines)`
- `PITCH.md`
- `TEAM.md`
- `readout-trace.json`
- `readout.html (evidence block)`
- `evals/cases.json`
- given files that differ from the shipped pack: `verify.py`, `eval_harness.py`, `bench.py`, `readout.py`, `setup.py`, `pod_sync.py`, `run.py`, `review.py`, `support/__init__.py`, `support/client.py`, `support/data.py`, `support/models.py`, `support/tools.py`, `support/trace.py`, `support/offline.py`, `support/mock_backend.py`, `support/mcp_client.py`, `support/mcp_server.py`, `support/mcp_selftest.py`, `support/access.py`, `support/keyscan.py`, `support/review.py`

Reviewer: `claude-sonnet-5-5`. Static read only: nothing in this repository was executed, and nothing was modified except this file. Larkspur Airlines is a fictional training scenario. Confidential, do not distribute.
