# Project rules

This repo is built by a Ralph loop (`loop.sh`, `PROMPT.md`). The loop writes the code. People and interactive agents change only the inputs: specs, `PROGRESS.md` rows, gates, the prompt, the loop and repo settings. Release plumbing is also an input under FR-0.31.

- Change inputs on a branch named `input/<topic>`. The inputs gate rejects input changes on any other branch.
- To fix code, add a row to `PROGRESS.md` or fix the spec. Do not hand-edit code under `src/` or `tests/`.
- The pre-push hook runs `scripts/gate.sh` without the full test suite; CI runs every test. Do not run the gate again by hand before a push.
- Score any reply to the owner with `scripts/check-reply.sh`.

## Token budget

Every step that spends model tokens must show its value in numbers, or it goes.

- No LLM code review agents. Two review runs on 2026-10-06 made 600 API calls and used 52.8 million cache-read, 4.2 million cache-write and 0.66 million output tokens. Both ended at the usage limit with zero findings. The independent review is the gate in the pre-push hook plus the CI run on a clean GitHub runner.
- Loop turns run with skills, MCP servers and subagents off. That cuts the context sent with each API call from 24,802 to 11,717 tokens (measured on 2026-10-06).
- The full test suite runs in CI only: 1.6 to 2.0 minutes there, over 60 minutes in the hook on this host (2026-10-08).
- `.ralph/usage.csv` logs the cost and tokens of each loop turn. Use it to judge any change to the loop.

## Review work

- Read spec 22 when a row cites FR-22: route choice with crossing and work cost, existing paths first, large sites, gates, remote places, true labels and names. It amends the FR-21 term "Bike path today". Where it changes page text, the amend-narrowly rule of spec 20 applies with `Amends: <test> per FR-22.<n>`; route and figure tests are never amended.
- Read spec 21 when a row cites FR-21: the map page with Google Maps links, its KML layer files, and the bike paths today on both maps. FR-21.2 amends the FR-20.9 map.
- Read spec 20 when a row cites FR-20: the five-minute page, its spots, stages, costs, wards and council plan. It wins over specs 13, 15, 16, 17 and 19 for the page. Its rulings answer the open input asks.
- Read spec 19 when a row cites FR-19: how my pick fits the TfNSW strategic corridors.
- Read spec 18 when a row cites FR-18. Releases build Bayside and Inner West (owner, 23 October 2026); the Corridors first option and the Superhighway review apply to Bayside. No council gets its own tuned settings.
- Read spec 17 when a row cites FR-17: network options, safety score and the disruption slider. It wins over specs 13, 15 and 16 for the report opening, map, options and slider. The report holds no survey.
- Read spec 16 when a row cites FR-16: community outcome and trade-offs, local works, delivery and honest unknowns. It amends the older report rules. The owner's example counts are never targets.
- Read spec 15 for a review row. It amends the earlier rules it names. Its case table states what tests and real proof must show.
- Spec 20 wins over old tests of page text, order or style. When a saved test asserts page text, order or style that spec 20 changes, amend that test narrowly to the spec 20 rule yourself: keep its name and every other check, and name the FR-20 rule in the commit body with `Amends: <test> per FR-20.<n>`. Do not stop the row for an input ruling on such a clash. Figures, recipes, hashes, determinism, size and the full-run file list stay as FR-0.35 says.
- Spec 20's W1.0 ruling permits one narrow change to `test_fr13_2_no_number_outside_a_figure_link_or_the_appendix`: remove written dates before its digit check.
- FR-0.35 permits the named legacy report tests to require added figure IDs and the FILES fixtures in report and full-run tests to require added public files. Keep the full-run exact file list and byte-hash test body intact. Keep old entries, order and all field, recipe, hash and link checks. Other old test bodies and cases stay intact. The contracts and red-green gates prove this narrow change.
- Feature rows keep tests first, with each new test failing on base. Only a pre-authorised `[proof]` row may pass on base through FR-0.27. Never invent a code change to make a proof test fail.
- Follow the proof steps and turn result schema in `PROMPT.md`. Keep a blocked row open and name the exact missing input. Do not repeat the same failed plan.
- The service starts on Sonnet/GPT-6.1 Sol at medium effort within the owner's $20 plans. A stalled turn raises effort on the same models. Opus/Astra need an explicit operator opt-in. Per-attempt costs and tokens go to `.ralph/model-usage.jsonl`; keep using `.ralph/usage.csv` for turn totals. Gates and real outputs judge the work, regardless of model.

- The service uses a detached controller worktree. Never edit `.ralph/control` from a model turn. The scheduler owns task and PR identity; waits are visible in `.ralph/status.json`.

- A saved new case absent from current main is unshipped. Spec 00 permits strengthening it with an unmet feature rule while keeping all its checks; the revised case still fails on fresh base. Old main cases stay intact.
- Each service turn uses a bounded worker scope. Keep builds in the foreground. Ship coherent tested parts through normal CI with the parent row open and clear limits; only full acceptance and fresh proof complete that row.
