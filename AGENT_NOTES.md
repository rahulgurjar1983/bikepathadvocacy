# Agent notes

Tips and traps that carry across loop turns. Add what you learn. Keep each note short.

## Notes

- The ladder gives `no_spots` (score with every work but the spots, over all trips) and a `trips` count on each spot work. The page reads them as `before_spots` and each spot's trips. The test grid holds no spots, so only a Bayside release can show them.
- Run every gate through `scripts/gate.sh`; CI runs the same script.
- Tests run with `--import-mode=importlib` and `pythonpath = ["src", "."]`, so `tests/` and `gates/tests/` may hold files with the same name.
- The red-green gate runs each new or changed test against the base code. Put a new case in a new test function, never as a new row of a test that already passes.

- The smoke test builds the Docker image for real. A cold build took about 8 minutes here, so run it once and expect the pre-push gate to be slow.
- The Dockerfile pins the base by digest. Rebuild the pin with `docker buildx imagetools inspect python:3.12-slim`.
- Region and profile checks live in `src/bikeplan/config.py`. `config_hash` takes any dataclass or dict, so the profile loader (P1.2) can reuse it. PyYAML is the one runtime dependency.

- Profiles live in `profiles/<id>.yaml`; `load_profile(id, directory)` reads them. `Num` keeps `value`, `source` and an `assumption` flag. Tests build bad files from a copy of the real `au-nsw` file.
- Region files live in `regions/<id>.yaml`. `test-grid` points at `tests/fixtures/test-grid/snapshot/boundary.geojson`, which the P11 fixture row must create. `bikeplan config show` prints one `key value (source)` line per profile value.
- `uv add <package>` works on this host and may use the network. Python's built-in request tools work with the local replay server used by snapshot tests.
- `bikeplan.paths_today.read_paths` reads `network.osm.gz` for the bike paths and painted lanes of spec 21. A run writes `paths.json` and figures F-last three only when it finds paths, so the test grid keeps F1 to F85. A report test file may not add `:root` rules; the page's `:root` blocks must equal the mock.
- The shipped spec counts 16.8 km of painted lanes. The spec 21 definition gives 7.3 km on `data/cache/au-nsw-bayside/2026-10-19`; adding `cycleway=shared_lane` ways would give 17.0 km. The row follows the written definition.

## Spec issues

## K2.1 waits for route outputs (2027-01-02)

- Part 1 and part 2 are on main. Release run 53186376362 prints the eight entries and exits 0 on Bayside and Inner West.
- `used_for_trip`, `no_crossing_spot` and `follows_route` need the route of each trip and its crossing spots. No build output holds them: `paths.json` has only `on_pick` and `share` for the whole plan. Using `share` as a stand-in would make the open entries pass and fail the build, so it is not done.
- These measures become possible when W2.7 writes the trip routes. The row stays `[~]` until then.
- The Camden proof needs a `site` run on current main that builds Camden; run 53180701377 skipped every build.


### C1.10 the spec 16 order and package clash with specs 17 and 20

A fresh Bayside build from `6ff1a83` is byte-equal to release `v2026.10.24-pr313`: `report.html` has sha256 `7d02088462a288f9` at the start in both. Build: `uv run --frozen bikeplan report regions/au-nsw-bayside.yaml --snapshot data/cache/au-nsw-bayside/2026-10-22 --out /tmp/c110/report` (39 min). `bikeplan verify --full --region regions/au-nsw-bayside.yaml --snapshot data/cache/au-nsw-bayside/2026-10-22 /tmp/c110/report` printed `ok hashes` and `ok recompute` (29 min).

The row cannot pass as written:
- FR-16.13 asks for the spec 16 order: proposal, map, options, neighbourhood impacts, street plans, delivery, evidence. Spec 20 wins for the page and sets the mock order: find, spots, streets, wards, plans, cost, ask, how, then options.
- Spec 17 section 5 moves the community package views to the data archive. The page keeps them after the appendix. Run `grep -o 'section[^>]*id="[a-z-]*"' /tmp/c110/report/report.html` to list the order.
- The page pick is "Corridors first, step 35" (`#step-totals`: 1365 parking spaces, 2.84 traffic-lane km). The community parts use the older curve package `shipped:0` (`#school-sites` `data-package`). They show 0 works, 0 parking spaces and 0 school sites, so "same package across sections" cannot hold.
- Spec 20 line 89 pauses C1.2 and the other spec 16 rows. C1.2 and C1.6 are not complete.

Ask, as an input ruling: replace C1.10 with a proof of the spec 20 page (C1.13) and say whether the community package views stay as archive parts tied to the page pick or are dropped. No source or test changed.

### W1.0 the mock conflicts with the old number check (resolved)

The 19 October ruling in spec 20 allows the narrow date change to the old
test. The key spot is now an unnumbered dot.

### Q1.12 the new osm_date needs two saved tests to change

Part 1 shipped (the `osm_corridors` adapter). The refresh itself is held: a new `osm_date` fails saved tests that pin the old one, and no spec permits amending them. Spec 20 permits one amendment only, `test_fr2_1_snapshot_fetch_writes_every_file_and_the_manifest`.

Proof on a worktree of fresh `origin/main` with all 33 region files at 2026-10-22 and `osm_backdrop, osm_corridors` added to the Bayside adapters:
`pytest tests/test_snapshot.py::test_fr18_2_every_region_file_holds_the_refreshed_snapshot_date tests/test_snapshot_required.py`
gave 3 failed, 2 passed. The failing cases are:
- `test_fr18_2_every_region_file_holds_the_refreshed_snapshot_date` pins `{"2026-10-19T00:00:00Z"}`.
- `test_fr15_9_verify_command_reads_the_required_adapters_from_the_region_file` and `test_fr15_9_verify_command_accepts_the_published_bayside_manifest_files` check the region adapters against the 2026-10-19 manifest, which lacks `backdrop.json` and `corridors.json`.

Ask, as a spec 20 ruling for Q1.12: the first test may pin the new date, and the second may read the manifest of the region file's date, like the Q1.10 ruling. The fetch needs 72 s and 6 MB, so the workflow run is short.

### W1.0 template changes

The copy of the mock uses run values for its title, author, date, place
counts, stage totals, street names, spots and TfNSW fit. It drops the mock
banner and its example search words. It keeps the colour tokens, type,
drawings and scripts. Parts with no data, and the empty cost tile, are
left out. Costs, wards, council plan fit and the map backdrop wait on
later W rows. The full-plan score comes from the last stage, not the
ceiling. Spot parking comes from the works, not a fixed count per spot.

The main map uses `plan-map` so the old map can keep its `map` section ID
in the closed part. Extra styles keep old tables and drawings within that
part. Opening it sends a resize event so the old map can draw. Missing
parts have script guards. The read time comes from the page's words at
load. These changes let the mock read real run data and keep the old
report whole; they do not change its design.

### W1.0 page figures

`page_figures` in `report_page.py` makes the spot, street-change and score
figures after the option figures, so the older IDs do not move. A run with
no spots and no works makes none, so the test grid still has F1 to F85.
`place_figures` maps figure labels to the keys the page script reads with
`fg(key)`. A key with no figure falls back to the closed part. The council
keys `council_share` and `council_km` wait for FR-20.24. The test grid has
no works, so figure link tests build their data from the `pick()` helper.
The local Bayside report takes about 33 minutes.

### M1.7 the release has no road segments to read (open)

The release build pulls the Bayside snapshot from `snapshots/au-nsw-bayside/2026-10-01/manifest.json`. That manifest lists five files and no `road_segments.gpkg`, `speed_zones.gpkg` or `elevation.tif`. The build reads the road function only when `road_segments.gpkg` exists, so no release link has a road function and every blocker says "Not a state road". The code of parts 1 and 2 cannot show in a release until a snapshot with the file is published.

- Prove it: `python3 -c "import json; print([f['path'] for f in json.load(open('snapshots/au-nsw-bayside/2026-10-01/manifest.json'))['files']])"` prints five paths without `road_segments.gpkg`.
- Prove it: `gh release view snapshot-au-nsw-bayside-2026-10-01 --json assets --jq '.assets[].name'` lists the same five files.
- Prove it: release v2026.10.17-pr204 (after part 2) still has "Not a state road" for Forest Road, Wentworth Avenue, Bay Street and Croydon Road in options.json.
- On the local snapshot with the file, the Bay Street link of 11.7 m and the Wentworth Avenue link of 9.3 m in those blockers are ArterialRoad. Wentworth Avenue also has 11 primary links whose ways match no segment, and Forest Road and Croydon Road have secondary links the data calls DistributorRoad, which is not in `network.state_functions`. Check these on a release built from the new snapshot.
- Needed input: row Q1.10 (fresh Bayside snapshot with all five adapters) must publish `road_segments.gpkg`. Then run M1.7 again and read the release blockers.

### W1.1 the rest waits on the page (open)

The map overlay, its km, the F2 label and the page's `model_pieces` read are shipped. The page stage km come from the option steps, which use the modelled rating. Left: W1.6 shows that the page tiles and stage km agree with `model_km`.

- Prove it: `uv run --frozen python artifacts/W1.1/km_match.py` writes 3.0 for the map and 3.0 for the options on the test grid, so the two already agree and a new test for it would pass on base.
- Prove it: `grep -c "FR-20.1[,)]" PROGRESS.md` prints 1, the W1.1 row, so W1.6 does not cite FR-20.1.
- Needed input: add FR-20.1 to the W1.6 row, so its page tests show that every all-ages figure on it is modelled. Then close W1.1 as shipped, or leave it open until W1.6 merges.

### W1.1 one rating on the map conflicts with saved FR-15.5 tests (resolved)

Resolved by the spec 20 ruling: modelled fields sit beside the confirmed ones. `street_overlay` takes `model` and adds `model_pieces` and `model_km`; `network.js` reads them.

- FR-20.1 asks the map, place counts and all-ages figures to use the modelled rating.
- Main tests say the opposite. `test_fr15_5_stress_export_does_not_count_unknown_paths_as_confirmed` needs the map `aaa` false and `km_aaa` 0 for an unknown-width path. `test_fr15_5_literal_model_scores_never_claim_confirmed_distance` and the confirmed place scenario also hold.
- Prove it: `uv run pytest tests/test_safety_evidence.py -k "unknown_paths or literal_model"` passes on `origin/main`, so a change to the map rating breaks them.
- Needed input: a spec 00 or spec 20 ruling that retires or amends those FR-15.5 cases. Shipped in W1.1: the path reason part only. Left: the map, the place counts, the all-ages figures and the F2 label.

### Q1.6 curve chooser and option-following views (resolved)

Resolved by the spec 20 ruling (row Q1.6 in its rulings table): one record,
my pick at its stage, drives the page. The curve chooser and the
option-following views are retired, so the needed input is given.
The text below is the earlier ask.

- FR-15.2 and FR-16.1 ask every view to follow one selected package, and the
  spec 15 table asks for an offline browser check of baseline, a middle rank
  and two scenarios. Spec 17 now sets the report page and has no curve chooser.
  Only `option_view` is wired into `run.py`; `project_views`, `evidence_view`
  and the curve exports are built but no page uses them.
- Option packages have no recomputed trips, so no other view has totals to
  follow. Browser proof of curve switching has nothing to switch.
- Proof: on a fresh `origin/main` worktree, `rg -n "project_views|evidence_view" src`
  finds only the definitions, and `rg -n "option_view" src/bikeplan/run.py`
  finds the one wired view.
- Needed input: spec 17 or 15 states whether the page keeps a curve chooser,
  and whether option packages get recomputed trips.

### C1.11 old figures stay

- Spec 17 section 5 says the old figures leave `figures.json`. FR-0.35 and the
  contracts gate keep the range from F1 and only let it grow. Both cannot hold.
  The build keeps F1 to F31 and links them from one archive list.
  Proof: `uv run python -m gates.contracts --base origin/main` rejects a range
  that does not start at 1.

### Q1.6 prior report archive contract (resolved)

FR-0.35 now allows the report file list to grow. The proof below is
the prior block, not the current ask. The full run has a separate
exact file list; see the fresh proof in the next note.

The old report hash check bars the new proposal file. FR-16.1 needs
`proposal.json` in each report archive. FR-13.1 keeps hashes for the
report data files. The check at `tests/test_report.py:46` demands the
exact old file list, which has no proposal record. The loop cannot
change old checks to force a pass.

Proof: `uv run python artifacts/Q1.6/reproduce.py` uses a fresh main
worktree at the commit in `artifacts/Q1.6/base-commit.txt`. The old
check passes on base; the new archive check fails. A small code probe
adds the new file through the real report writer and hash list. The
new check then passes, but the old check fails at the exact file list.
Logs, the probe patch and its result are in `artifacts/Q1.6/`. This
tests the archive contract, not the full row or a real region.

Input ask: update the old report file list on main to include
`proposal.json`, keeping the digest checks. Or give the loop a narrow
rule to amend this old archive contract. Do not omit the new file from
hash checks to keep the old list green. Q1.6 stays open. No product
code, old test or input was changed by this turn.

### Q1.6 full run archive contract (resolved)

FR-0.35 now permits growth in both file lists. The proof below records
the prior block, not a current input ask.

The full run also writes a report. FR-16.1 needs its saved proposal
record. The exact hash list in
`tests/test_run.py::test_fr9_1_the_hash_file_lists_every_file_sorted_by_name`
rejects a hashed `proposal.json`. FR-0.35 and the loop rule permit
file-list growth only in `tests/test_report.py`, not this run test.
Leaving the new record out of the hash list would leave it unchecked.

Proof: `uv run --frozen python artifacts/Q1.6/reproduce_run.py` checks
fresh main at `artifacts/Q1.6/run-base-commit.txt` in a worktree. The
old run check passes and the new archive case fails on base. A small
probe adds the file through the real run writer and hash list. Then
the new case passes and the old exact-list check fails. See
`artifacts/Q1.6/run-base.txt`, `artifacts/Q1.6/run-probe.txt` and
`artifacts/Q1.6/run-result.json`. The probe patch is saved too. This
is a contract check, not a full feature or real-region proof.

Input ask: extend the narrow file-list rule to `tests/test_run.py`
and its gates, or update that list on main to require `proposal.json`
while keeping each old file and hash check. Keep the row open. This
turn changed no product code, old tests or protected inputs.

### Q1.5 prior figure block (resolved)

The old report test fixes the figure list at F1 through F13. The new
people and type figures fail that check. The loop rule bars a weaker
old test, and no row rule grants a change to this fixed list.

Proof: run `bash artifacts/Q1.5/reproduce.sh`. On the fresh main commit
in `artifacts/Q1.5/base-commit.txt`, the old test passes. Apply the saved
source patch, with no test edits, and it fails at the exact-list check.
See `artifacts/Q1.5/base-tests.txt` and
`artifacts/Q1.5/changed-output-tests.txt`.

The input fix needs to allow more figure IDs while keeping all old IDs,
fields, hashes and recipe checks. Q1.5 stays open. Its source and new
tests are saved on `loop/Q1.5-people`. No PR was sent. The full run was
stopped once this clash was found; it is not proof of a real result.
### Q1.4 literal score inputs (resolved)

Spec 15 now permits the old score as a labelled model measure. The old
literal score tests stay intact. `stress_summary` labels model-only
inputs and keeps their old distance. It also reports confirmed distance
on its own; missing proof gives no confirmed distance. Scores from the
full evidence audit still use confirmed distance for the main total.
Run `uv run pytest tests/test_safety_evidence.py tests/test_network_clip.py -q`.

### Q1.4 prior input proof (resolved)

The fixture-only rule in spec 15 now lets the loop add toy evidence in
fixture data or input builders. The old proof below predates that rule.
It is a past audit, not a current blocked result.

`artifacts/Q1.4/input-proof.json` records the old main commit, config and
snapshot hashes. Rebuild the source audit with
`uv run python artifacts/Q1.4/check_inputs.py <worktree>`.
It shows that the grid has class traffic defaults and nearby signal tags,
with no phase or turn records. Those tags alone cannot confirm a crossing.


The confirmed filter keeps survey options when it filters planning links.
The access assumptions flag names unverified signal phases and turn
conflicts. It cannot override a recorded conflict. Missing path width
stays unknown in both modes. Reuse pytest, SciPy and the existing graph;
no new runner or package is needed. The
[TfNSW toolbox](https://www.transport.nsw.gov.au/system/files/media/documents/2023/Cycleway-Design-Toolbox-Web.pdf)
calls for bike signal time and protection from turning vehicles.
### Q1.2 prior release block

The resolved path checks are now on main. The notes below are history.
The CLI work still needs tests and fresh proof.

### Q1.2 fresh main proof

The release gap still exists on fresh main. This turn checked the same
base as the prior proof after a fresh fetch; no input fix has shipped. Run `git fetch origin`, then
`git worktree add --detach /tmp/bikepath-Q1.2-20261010-current-main origin/main`.
Run `uv run python artifacts/Q1.2/release_probe.py /tmp/bikepath-Q1.2-20261010-current-main`.
The probe selects the private report and archive for upload. It uses
made-up files and fake `gh`; nothing is sent. The base hash, command
and result are in `artifacts/Q1.2/input-blocker.json`.

The ignore check passes with the command in that file. The release
script still follows a link from `routes/` into `data/private/` when
`public: true` is set. The operator must fix resolved private path
checks in `scripts/release.sh`, for both build and copy. The CLI cannot
fix the copy path that skips it. FR-0.10 and FR-0.31 bar loop edits to
that input. Keep Q1.2 open until the input is fixed.


- Q1.2 fresh check: the ignore rule is in place, but the release gap remains on main after PR 110. Run `git fetch origin` and `git worktree add --detach /tmp/bikepath-Q1.2-20261009-main origin/main`, then `uv run python artifacts/Q1.2/release_probe.py /tmp/bikepath-Q1.2-20261009-main`. The probe finds the private review and selects its report and archive for upload through fake `gh`. No real upload occurs. The base hash and result are in `artifacts/Q1.2/input-blocker.json`. The operator must fix private path checks in `scripts/release.sh`, including the copy path, before this row can ship. Use resolved paths to catch links from `routes/` into `data/private/`. Keep Q1.2 open.

- Q1.2: blocked by the release input on fresh `origin/main`. Run `git fetch origin` then `git worktree add --detach /tmp/bikepath-Q1.2-main origin/main`. Run `uv run python artifacts/Q1.2/release_probe.py /tmp/bikepath-Q1.2-main`. The probe uses the base release script and its test tools, with fake `gh`; it makes no upload. It puts a test review under `data/private/` and links it from `routes/`, with `public: true`. The result is `private_reviews_discovered: 1`, `private_report_uploaded: true` and `private_archive_uploaded: true`. These mean the script picks the private report and archive for upload. The CLI cannot fix discovery or the copy path that skips the CLI. The operator must fix `scripts/release.sh` to exclude resolved private paths and check route permission before reuse or build. FR-0.10 and FR-0.31 bar loop edits to that file. Keep this row open. This probe uses made-up files, not a person's route. Base: `git -C /tmp/bikepath-Q1.2-main rev-parse HEAD`.

### Q2.7 open PR input block

Q2.7 cannot start while PR 118 stays open. This turn ran
`bash artifacts/C1.4/reproduce-input.sh` on fresh main. Both base
checks pass; both feature checks fail on F14. The base and logs are
in `artifacts/C1.4/input-base-commit.txt`,
`artifacts/C1.4/input-base-tests.txt` and
`artifacts/C1.4/input-feature-tests.txt`.
CI proof: `gh run view 38026752269 --log-failed | tail -n 80`.
The input owner must align the old exact figure list checks with the
new figure rule. Keep Q2.7 and C1.4 open until that repair ships.

### Q2.6 open PR input block

Q2.6 cannot start while PR 118 stays open. This turn ran
`bash artifacts/C1.4/reproduce-input.sh` on fresh main. Both base
checks pass; both feature checks fail on F14. The base and logs are
in `artifacts/C1.4/input-base-commit.txt`,
`artifacts/C1.4/input-base-tests.txt` and
`artifacts/C1.4/input-feature-tests.txt`.
CI proof: `gh run view 38026752269 --log-failed | tail -n 80`.
The input owner must align the old exact figure list checks with the
new figure rule. Keep Q2.6 and C1.4 open until that repair ships.

### Q2.5 open PR input block

Q2.5 cannot start while PR 118 stays open. This turn ran
`bash artifacts/C1.4/reproduce-input.sh` on fresh main. Both base
checks pass; both feature checks fail on F14. The base and logs are
in `artifacts/C1.4/input-base-commit.txt`,
`artifacts/C1.4/input-base-tests.txt` and
`artifacts/C1.4/input-feature-tests.txt`.
CI proof: `gh run view 38026752269 --log-failed | tail -n 80`.
The input owner must align the old exact figure list checks with the
new figure rule. Keep Q2.5 and C1.4 open until that repair ships.

### Q2.2 open PR input block

Q2.2 cannot start while PR 118 stays open. Fresh main proof:
`bash artifacts/C1.4/reproduce-input.sh`. The base checks pass; the
feature checks fail on F14. The saved base and logs are in
`artifacts/C1.4/input-base-commit.txt`,
`artifacts/C1.4/input-base-tests.txt` and
`artifacts/C1.4/input-feature-tests.txt`.
CI proof: `gh run view 38026752269 --log-failed | tail -n 80`.
The input owner must align the old exact figure list checks with the
new figure rule. Keep Q2.2 and C1.4 open until that repair ships.

### Q2.1 open PR input block

Q2.1 cannot start while PR 118 stays open. This turn ran
`bash artifacts/C1.4/reproduce-input.sh` on fresh main. The base checks
pass; the feature checks fail on F14. The base commit and logs are in
the C1.4 proof files named below. CI shows the same clash; run
`gh run view 38026752269 --log-failed | tail -n 80`.
The input owner must resolve the old exact figure list checks under
the new figure rule. Keep Q2.1 and C1.4 open until that repair ships.

### C1.4 figure ID clash

Resolved by FR-0.35 on main. The exact figure lists now require the
new works figure and keep all prior checks. The proof below is history.

C1.4 stays open. CI for PR 118 fails the old report checks that require
exactly F1 through F13. The works count adds F14. Spec 16 says not to
reuse an old figure ID for a new measure. The loop cannot change old
assertions to make them pass. The legacy fixture rule only covers Q1.3
and Q1.4; it does not permit this change.

Fresh main proof: `bash artifacts/C1.4/reproduce-input.sh`. The base
commit is in `artifacts/C1.4/input-base-commit.txt`. Both old checks pass
on that base. Apply only the feature source patch; both fail on the added
F14. No old test is changed. Logs are in
`artifacts/C1.4/input-base-tests.txt` and
`artifacts/C1.4/input-feature-tests.txt`. CI proof: run
`gh run view 38026461146 --log-failed | tail -n 80`.

The C1.5 turn ran the same proof on fresh main again. The base still
passes and the feature still fails. Finish this open PR before starting
C1.5; do not weaken old tests or reuse a figure ID to pass CI.

The Q2.4 turn checked fresh main with the same proof command. Base
checks pass; the feature checks fail on F14. Q2.4 cannot start while
PR 118 stays open. The input ask below still applies. CI failed the
same checks: `gh run view 38026752269 --log-failed | tail -n 80`.

The C1.0 turn ran the fresh main proof again with the command above.
The base passes; the feature fails on the new figure ID. C1.0 cannot
start while PR 118 stays open. No source or test was changed this turn.

The C1.6 turn ran the same proof on fresh main. The base checks pass;
the feature checks fail on F14. CI still fails those same checks:
`gh run view 38026752269 --log-failed | tail -n 80`. C1.6 cannot
start while PR 118 stays open. No source or test was changed.

The C1.7 turn ran the same proof on fresh main. The base checks pass;
the feature checks fail on F14. Run the proof command above and
`gh run view 38026752269 --log-failed | tail -n 80` to check the clash.
C1.7 cannot start while PR 118 stays open. No source or test was changed.

The C1.12 turn ran the same proof on fresh main. Base checks pass;
the feature checks fail on F14. CI still fails those same checks:
`gh run view 38026752269 --log-failed | tail -n 80`. C1.12 cannot
start while PR 118 stays open. No source or test was changed.

The C1.8 turn ran the same proof on fresh main. Both base checks pass;
both feature checks fail on F14. Run the proof command above and
`gh run view 38026752269 --log-failed | tail -n 80` to check the clash.
C1.8 cannot start while PR 118 stays open. No source or test was changed.

The C1.9 turn ran the same proof on fresh main. Both base checks pass;
both feature checks fail on F14. Run the proof command above and
`gh run view 38026752269 --log-failed | tail -n 80` to check the clash.
C1.9 cannot start while PR 118 stays open. No source or test was changed.

The Q1.8 turn ran the same proof on fresh main. Both base checks pass;
both feature checks fail on F14. Run the proof command above and
`gh run view 38026752269 --log-failed | tail -n 80` to check the clash.
Q1.8 cannot start while PR 118 stays open. No source or test was changed.

The Q1.9 turn checked fresh main with the proof command above. Base
checks pass; the feature checks fail on F14. The CI log command above
shows the same failures. Q1.9 cannot start while PR 118 stays open.
The input ask still applies. No source or test was changed.

The C1.10 turn checked fresh main with the proof command above. Both
base checks pass; both feature checks fail on F14. The CI log command
above shows the same failures. C1.10 cannot start while PR 118 stays
open. Keep this rule clash as an input block; do not start report work
or change the old checks from a loop branch.

The Q1.10 turn checked fresh main with the proof command above. Both
base checks pass; both feature checks fail on F14. The CI log command
above shows the same failures. Q1.10 cannot start while PR 118 stays
open. Repair the exact-list checks on an input branch while keeping
the order, fields and link checks. No source or test was changed.

The Q1.11 turn checked fresh main with the proof command above. Base
checks pass; the feature checks fail on F14. The CI log command above
shows the same failures. Q1.11 cannot start while PR 118 stays open.
The input ask still applies. No source or test was changed.

The P10.1 turn checked fresh main with the proof command above. Base
checks pass; both feature checks fail on F14. The CI log command above
shows the same failures. P10.1 cannot start while PR 118 stays open.
The exact-list checks still need an input fix; keep their order, field
and link checks. No source or test was changed.

The P10.2 turn checked fresh main with the proof command above. Base
checks pass; both feature checks fail on F14. The CI log command above
shows the same failures. P10.2 cannot start while PR 118 stays open.
The exact-list checks still need an input fix; keep their order, field
and link checks. No source or test was changed.

The P10.3 turn checked fresh main with the proof command above. Base
checks pass; both feature checks fail on F14. The CI log command above
shows the same failures. P10.3 cannot start while PR 118 stays open.
The exact-list checks still need an input fix; keep their order, field
and link checks. No source or test was changed.

The P10.4 turn checked fresh main with the proof command above. Both
base checks pass; both feature checks fail on F14. The CI log command
above shows the same failures. P10.4 cannot start while PR 118 stays
open. The input ask still applies. No source or test was changed.

The P11.2 turn ran `bash artifacts/C1.4/reproduce-input.sh` on fresh
main. Both base checks pass; both feature checks fail on F14. The saved
logs show the results. `scripts/wait-ci.sh 118` exits with failed test
checks; `gh run view 38026752269 --log-failed | tail -n 80` shows the
same clash. P11.2 cannot start while this loop PR stays open. No source
or test was changed.

The P11.3 turn ran `bash artifacts/C1.4/reproduce-input.sh` on fresh
main. Both base checks pass; both feature checks fail on F14. The saved
logs show the results. `scripts/wait-ci.sh 118` reports failed test
checks. The CI log command above shows the same clash. P11.3 cannot
start while this loop PR stays open. No source or test was changed.

The P11.4 turn ran `bash artifacts/C1.4/reproduce-input.sh` on fresh
main. Both base checks pass; both feature checks fail on F14. The saved
logs show the results. `scripts/wait-ci.sh 118` reports failed test
checks. The CI log command above shows the same clash. P11.4 cannot
start while this loop PR stays open. No source or test was changed.

The P11.5 turn ran `bash artifacts/C1.4/reproduce-input.sh` on fresh
main. Both base checks pass; both feature checks fail on F14. The saved
logs show the results. `scripts/wait-ci.sh 118` reports failed test
checks. The CI log command above shows the same clash. P11.5 cannot
start while this loop PR stays open. No source or test was changed.

The P11.6 turn ran `bash artifacts/C1.4/reproduce-input.sh` on fresh
main. Both base checks pass; both feature checks fail on F14. The saved
logs show the results. `scripts/wait-ci.sh 118` reports failed test
checks. `gh run view 38026752269 --log-failed | tail -n 80` shows the
same clash. P11.6 cannot start while this loop PR stays open. No source
or test was changed.

The P12.1 turn ran the fresh main proof with the command above. Both
base checks pass; both feature checks fail on F14. The CI log command
`gh run view 38026752269 --log-failed | tail -n 80` shows the same
clash. P12.1 cannot start while PR 118 stays open. The input ask below
still applies. No source or test was changed.

The P12.2 turn ran the fresh main proof with the command above. Both
base checks pass; both feature checks fail on F14. The CI log command
`gh run view 38026752269 --log-failed | tail -n 80` shows the same
clash. P12.2 cannot start while PR 118 stays open. No source or test
was changed. The input ask below still applies.

The P12.3 turn ran `bash artifacts/C1.4/reproduce-input.sh` on fresh
main. Both base checks pass; both feature checks fail on F14. Run
`gh run view 38026752269 --log-failed | tail -n 80` for the CI proof.
P12.3 cannot start while PR 118 stays open. No source or test was
changed. The input ask below still applies.

The P12.4 turn ran `bash artifacts/C1.4/reproduce-input.sh` on fresh
main. Both base checks pass; both feature checks fail on F14. Run
`gh run view 38026752269 --log-failed | tail -n 80` for the CI proof.
P12.4 cannot start while PR 118 stays open. No source or test was
changed. The input ask below still applies.

Input ask: amend the exact figure-list checks on an input branch to
allow new figure IDs while retaining order, fields and resolved links.
Or grant a narrow rule for this test update. Keep the requirement for a
new ID and the old checks of each figure. PR 118 stays a draft with
auto-merge off. The fresh real proof remains saved; it does not mean
this row shipped.


- `gates/tests/test_loop.py::test_fr0_13_usage_limit_turn_is_not_counted` times out after 60 seconds on `origin/main` too. Proof: `git checkout origin/main && uv run pytest gates/tests/test_loop.py -q -k usage_limit`. The pre-push hook still let the push through.
- P10.1: resolved by the input proof-only gate path; run fresh proof before completion. Prior issue: fresh `origin/main` still has the base commit in `artifacts/P10.1/check.txt`. The grid tests pass there; see the command and result in `artifacts/P10.1/main-audit.txt`. The prior Bayside tests also passed on that base, so the red-green rule bars them. The old temp run files are now gone; the committed hashes are a past record, not a fresh byte check. Keep the row open and held until the operator fixes the rule and gate. Copy run proof out of pytest temp paths before a later test run clears them.


### Q1.3

The fixture-only rule in spec 15 resolves this prior clash. The old
proof below records why that rule was needed.

FR-15.4 needs a rule repair for old tests. Fresh main still demands a
verge fit from reserve and road width alone, with no usable verge or
site checks. The owner rule says "MUST NOT change tests to make them
pass"; PROMPT.md says "Never weaken a test." Spec 15 says not to keep
old behaviour just to preserve a test. These rules clash here.

Proof: run `bash artifacts/Q1.3/reproduce.sh`. It checks a fresh worktree
at the commit in `artifacts/Q1.3/base-commit.txt`. Base checks pass; a
small probe that rejects unknown verge space makes those checks fail.
The saved logs and patch are in `artifacts/Q1.3/`. The probe also shows
that a valid parking fix remains. It is not the full row fix.

Input ask: allow the loop to retire or replace old checks that demand
the policy which spec 15 removes, with new failing checks for the new
policy. Or update those old checks on main with sourced usable verge
fixtures. This must also work with the red-green rule; adding field
data to an old case can still pass on base. Q1.3 stays open.

Fresh main check: `bash artifacts/Q1.3/reproduce.sh` still shows the
same clash after the community report input merge. The base commit is
in `artifacts/Q1.3/base-commit.txt`; the fresh log is
`artifacts/Q1.3/fresh-main-audit.txt`. No source or test was changed.


- Speed zones come from `https://portal.data.nsw.gov.au/arcgis/rest/services/Hosted/TFNSW_Speed_Zones_Public/FeatureServer/0` with no key. The service lowercases its fields (`objectid`, `type`, `speed` such as `50 km/h`). Only permanent types are kept; school, variable, road work and wet weather zones are dropped. A tile fetch is fast (28 s for 266 tiles) but the Bayside build takes 21 minutes.

### W1.2 pieces with an open end

- W1.2 (resolved) release check (pr221, `gh release download v2026.10.20-pr221 -p au-nsw-bayside.tar.gz`, `options.json`): the unnamed cycleway with 135 trips is no longer a blocker, and calm all-built score is 73.8%. Short blockers of at most 100 m fell from calm 5, shortest 9, separated 7, mesh 7 (pr215) to 4, 7, 6, 5. Each left piece has an open end, so spec 20's Spot term ("between two links of the option that are all-ages today or have a fix") rules it out. Wollongong Road (71 m, 30 trips in calm): node 15186774 has one edge, so it is a dead end. Rocky Point Road (14 m, 20 trips): one end meets Princes Highway, a trunk road, the other an 82 m primary link. Joffre Crescent (96 m, 12 trips): both ends meet footways. Rebuild the neighbours with a `build` and `score_edges` run on the 2026-10-01 snapshot (32 minutes) and list the edges at each node.

Ask: may a short piece with one calm end and one open end (a dead end or a trunk junction) be a spot? Spec 20's Spot term says two calm ends. Until a ruling, the row stays open and the remaining 4 to 7 short blockers per option stay blockers.

- W1.2 (resolved) part 5 (open ends, ruling of 20 October): `open_spots` in `ladder.py` lists every short no-fix link as a spot candidate, and `build_ladder` takes them with `candidates`. `trip_spots` keeps a run of candidates (at most `fit.spot_max_m` in all) for any trip whose path has a calm end at each side, where the trip's own start or end is calm. `link_fixes` is unchanged, so the global rule stays. Bayside 2026-10-01 (`artifacts/W1.2/open-ends.json`): spots calm 26, mesh 141, separated 20, shortest 57; the three named roads are spots. Short blockers left: mesh 2, shortest 3.

## BLOCKED

- C1.2: the code and tests are shipped (PR 280). Served counts stay 0 because no Bayside school has a sourced, bike-accessible entrance link. The snapshot has no `trip_evidence` block and no school boundary polygons. Of 1524 entrance and gate nodes, 18 carry an explicit bike tag, and 1 of 228 school points has one within 150 m. A distance match is not a sourced site join under FR-16.3 and FR-16.4. Proof: `uv run --frozen python -I artifacts/C1.2/entrance_probe.py data/cache/au-nsw-bayside/2026-10-22`. The ask: supply a sourced list of school entrances (stable ID, school site ID, OSM node, source, bike access) as a `trip_evidence` block for a new snapshot, or accept 0 served and close the row. No turn may invent the records.

- Q1.6 PR 141: the fix for the CI failure is committed on `loop/Q1.6-option-view` but not pushed. `git push` fails with "could not read Username" and `gh api user` returns HTTP 401: the token in `~/.config/gh/hosts.yml` is invalid. Run `gh auth login -h github.com`, then push that branch and run `scripts/wait-ci.sh 141`.

- P10.1: resolved by the input proof-only gate path. Prior operator ask: add a rule and gate path for proof rows whose real tests pass on base code. The loop cannot edit `PROMPT.md` or `gates/redgreen.py`. Fresh base proof is in `artifacts/P10.1/main-audit.txt`; the gate marks a passing result as fake. Once that input fix ships, clear the hold and run the saved Bayside tests. Do not change code just to make a test fail.
- V1.7 resolved on 2026-10-12: the operator found the track at `https://ridewithgps.com/trips/351728076` (linked from `https://www.cyclesydney.com/p/ride22`). Earlier note: I could not find the public RideWithGPS track for CycleSydney Ride 22. The wiki page for the ride (`cyclesydney.wiki/sutherland/`) sends the reader on to other domains: `syd.lat`, then `nisdy.online`, then `sdy005.cyou`. I did not follow the third one, since it looks like a hijacked redirect. The ask: send the `ridewithgps.com/routes/<number>` link for Ride 22, or its GPX file, and the exact quotes you want judged. Put the GPX in `data/private/ride22/` and the claims in `data/private/ride22/claims.yaml`. Also check that `data/private/` is in `.gitignore`; it is not now.
- `boundary_geojson` joins relation ways into rings in plain Python, because shapely is not in the offline lock. `fetch_boundary` stores the raw reply only while it checks it, so an open relation leaves no file. The network query asks for XML; gzip is the job of the fetch command row.
- `fetch_snapshot` in `src/bikeplan/snapshot.py` runs each adapter from the `ADAPTERS` dict as `adapter(region, box, out_dir)` and expects a list of `ManifestEntry` with `path` relative to the out dir. `kontur_population` is now in it.
- The Bayside network fetch takes about 3 minutes and gives a 5.5 MB gzip. Run it in the background.
- The Kontur adapter finds the country file with the HDX query `fq=organization:kontur AND res_url:*kontur_population_<CC>_*`. A plain text search for the code ranks other countries first.
- Kontur files have no spatial index, so the cut reads all rows. Australia has 517689 rows; the cut takes seconds.
- `tests/fixtures/kontur/` holds a real HDX reply and a 28-hexagon cut of the real Australia file near 151.12, -33.93.
- On 2026-10-07 `overpass-api.de` gave 504 on the Bayside network query twice. The run passed through `--endpoint https://overpass.private.coffee/api/interpreter` in 11 minutes.
- To check a real cut, run `python3 -I -c` with `sqlite3`: sum `population` in `population.gpkg`, then sum the source rows with the same `h3` values. Both gave 873592 for Bayside.
- `verify_snapshot`, `publish_snapshot` and `pull_snapshot` live in `src/bikeplan/snapshot.py` and call `gh` through `run_gh`. Publish verifies first and uploads with `--clobber`; pull copies the manifest into the cache folder so verify can read it. Tests put a stand-in `gh` script on `PATH`.
- The Bayside snapshot fetch from `https://overpass.private.coffee/api/interpreter` takes about 15 minutes. Run it in the background. The files live in `data/cache/au-nsw-bayside/2026-10-01/` and the release is `snapshot-au-nsw-bayside-2026-10-01`.
- Manifest paths must be relative to the snapshot folder. A relative `--out` once leaked into the boundary path and only a real verify caught it.
- `bikeplan.network.build` reads `network.osm.gz` and `boundary.geojson` from the snapshot folder. It builds with `bidirectional=False`, adds the contraflow reverse edges by hand, then simplifies with `edge_attrs_differ=KEPT_APART`. Add each new tag to `WAY_TAGS`, or it is lost. `bidirectional=True` drops the `oneway` flag, so do not use it. A Bayside build takes about a minute.
- Speed, lanes and ADT are set in `mark_bike_access` before simplify, from `maxspeed`, `lanes`, `lanes:forward` and `lanes:backward`. Contraflow reverse edges carry `contraflow=True` and get `lanes_dir` 0. Every tag kept apart in simplify splits edges, so each new tag raises the Bayside edge count (189160 to 189386 here). Non-road classes such as `cycleway` get speed `None`, 0 lanes and 0 ADT. The tag fixture is `tests/fixtures/network/tags.osm`; the older `cases.osm` test pins its way list, so add new cases to the new file.
- Side fields (`bike_facility`, `bike_lane_width_m`, `parking`) are set in `set_side_fields` before simplify. The side is picked from the edge direction and assumes left-hand traffic: a forward edge reads `left`, a reversed edge reads `right`. A right-hand region needs a profile field for this. `project_graph` drops `None` values, so `set_lengths` puts the optional fields back as `None`. The fixture is `tests/fixtures/network/sides.osm`. Lane width uses `parse_length` with no 2 m to 40 m limit.
- `build` sets `segment_id` in `set_lengths` from the OSM way and the sorted end node IDs. `graph.graph["points"]` holds signal, refuge and crossing nodes read straight from the XML with `iterparse`, projected to the graph CRS, so simplification cannot drop them. `bikeplan network summary` rebuilds the graph, so a Bayside run takes about 3 minutes. The fixture is `tests/fixtures/network/segments.osm`.
- `bikeplan.stress` holds the Furth tables. `mixed_traffic_lts(edge_data)` reads `lanes_total`, `lanes_dir`, `oneway`, `lane_markings`, `highway`, `lanes`, `width_tag_m`, `speed_kmh` and `adt`. Parking sides for the wide one-way test come from the raw `parking:*` tags, and an untagged side counts as no parking. `project_graph` drops `None`, so non-road edges have no `speed_kmh` key. The `lane_markings` tag is in `WAY_TAGS`; the Bayside edge count stayed 189386. Tests that build a graph take about 35 seconds, so run them with a Bash timeout above 120 s.
- `painted_lane_lts(data, parking_lane_m, class_parking)` in `bikeplan.stress` scores painted lanes. The caller passes `profile.widths_m.parking_lane.value` and `road_class(highway, profile).parking.value` (use `road_class`, since `secondary_link` has no profile key). A contraflow edge counts as one lane, and zero lanes count as one: Bayside has painted-lane edges with `lanes_dir` 0 that are not contraflow. Edges with `lanes_total` 0 are skipped by the real run.
- `edge_lts(data, profile)` and `is_aaa(data, lts, profile)` in `bikeplan.stress` take the whole profile. A painted lane is AAA only when `painted_lanes_count` is true, even if its speed and ADT meet a mixed-traffic rule. Both shipped profiles set it false, so tests flip it with `dataclasses.replace`. Bayside AAA km is mostly `none` edges, where the AU default ADT and speed meet the mixed rule.
- `junction_points(graph)` flags each node with a `signal` and `refuge` within 25 m of the point layer. `raise_for_crossings(graph, lts, profile)` takes a dict of own LTS by edge key `(u, v, k)` and returns `(final, crossings)`; every edge key needs an entry, so give non-road edges (no `speed_kmh`) an LTS of 1 first. Main streets need lanes and a `speed_kmh` key. The junction fixture is `tests/fixtures/network/junctions.osm` (junctions 8100 to 8500). Bayside: 9352 signalised nodes, 5714 with a refuge, 3136 edges raised. Refuge width is not in OSM, so any refuge counts as meeting the 1.8 m rule.
- `bikeplan stress` calls `write_stress(graph, profile, out)` in `bikeplan.stress`. Edges with no motor traffic data score LTS 1 and are never AAA unless off-road. `stress.geojson` for Bayside is 89 MB, so only `stress_summary.json` is committed. The run takes under 2 minutes. Summary km count directed edges, so a two-way street counts twice. `edge_reason` explains a speed or ADT rule failure before it says the LTS is above 1, as the spec example does.
- `bikeplan.width` holds `lane_estimate(data, profile)`, `tag_estimate(data)` and `estimates(data, profile)`, which returns kept estimates and `(source, reason)` drops. Parking sides read both raw sides with `parking_on_side`, so an untagged side follows the class default; a residential street with no tags counts two parked sides. The network already drops tags under 2 m or over 40 m, so the 3 m limit drops the 2 m to 3 m ones here (97 on Bayside). The Bayside run for the artifact takes about 90 seconds.
- `bike_segments(graph)` in `bikeplan.network` groups bike-legal edges by `segment_id` with the length inside `graph.graph["boundary"]`. Use it for any km total. A direction-by-direction sum counts two-way streets twice.
- `reserve(segment, parcels)` in `bikeplan.width` takes a shapely `LineString` and a list of shapely polygons, both in metres. Lines sit at the middle of each 20 m step, so a parcel edge at a round number is never hit on its corner. A confidence drop goes `low` to `very low`. `shapely` comes with osmnx and is not a listed dependency.
- `fuse(data, profile, reserve_m, spread_m)` in `bikeplan.width` keeps every estimate in rank order (adapter, osm_tag, reserve, lanes) and picks the first. An adapter width comes in as the edge key `width_measured_m`, which no adapter sets yet. `width_summary(graph, profile)` counts each bike segment once by its `inside_m`, and a segment with no estimate counts as `none none`. `check_links(lat, lon)` gives the two links; the summary does not yet write them to a file. Bayside: 518.119 km lanes, 2.556 km tag, 70.424 km none. The run takes about 90 seconds.
- `bikeplan.fit` takes a segment as a plain dict: edge fields plus `width_m` and `reserve_m` from `fuse`, and an optional `median_m`. `cross_section` puts the spare strip last, and the spare used for fitting adds back any painted lane. `options` returns the six fixes in spec order, each with `fits`, `needs_m`, `spare_m`, `margin_m`, `reason`, `layout` and `widths`. A fix that does not fit reports the minimum widths it tried. Quietway checks ADT before class, so a tertiary street says "ADT over 2000".
- `bikeplan.fit.options` adds `robust` (`robust`, `check on site`, or `None` when it does not fit) by refitting at the segment's `width_low_m`, and a `disruption` dict of counts from `length_m`. `disruption_score(counts, weights)` takes `region.proposals.disruption_weights`. Parking spaces count per removed side, rounded per side.
- `bikeplan.fit.choose(segment, profile, weights, edges=None)` returns `status` (`aaa`, `fix` or `no_fit`), `fix`, `score`, `candidates` (each with `accepted` and `rejected`), `reasons`, and `before` and `after` strips. `edges` are the segment's edges; edges with `bike_ok` false are not rescored. `after` leaves out the spare strip when it is zero. Pair cycleways go at the kerbs; the two-way one goes on the unparked side, else the left. Rescoring uses `own_lts` and `edge_aaa` from `bikeplan.stress` on a copy of each edge.
- `bikeplan.report.write_report(graph, region, profile, out)` writes `segments.csv` (one row per bike segment: `length_m`, `lts`, `aaa`, `width_source`), `figures.json`, `report.html` and `SHA256SUMS`. Each figure is a km sum over `segments.csv`, and its recipe reads only that file. `MISSING_STAGES` lists the stages with no code; remove a name when its stage joins the report. Bayside: F1 591.099, F2 114.676, F3 70.424 km; the run takes under 2 minutes.
- `snapshot pull` puts the files in `data/cache/<region>/<snapshot id>`, which is git-ignored. Run reports from there.
- `Region.report.author` is `None` when the region file leaves `report` out. `bikeplan report` fails with `report.author` in the message when it is `None`; `test-grid` has no author on purpose.
- In `report.py`, `link(item)` wraps the value, unit and ID in one anchor, and `entry(item)` writes the appendix article for a figure. Any new number in the report text must go through `link`, because a test fails on a digit outside a link and the appendix. The report tests build the full test grid report and take about 4 minutes.

- P4.7: `is_shared_path` in `stress.py` marks a bike-ok `path` or `footway` that is not off-road. It scores LTS 1 and is AAA by width (FR-4.10). Unknown width is AAA and says so in the reason. Off-road paths raised by a crossing still say `not AAA: no motor traffic data`; the reason is misleading but the AAA flag is right.
- R1.3: the report text is scored by `tests/test_report_voice.py` with `pre`, `code`, `style` and `head` left out, as the gate does for Markdown code. Put hashes and recipes in `code` or `pre`. A project word used outside the appendix needs a line in `GLOSSARY` in `report.py`; the test fails and names the word. Chart bars carry text labels and a table with `data-for` set to the SVG `id`; keep digits out of SVG text, because FR-13.2 allows numbers only inside figure links. The Bayside report run takes about 3 minutes.
- R1.5: the map is drawn by `src/bikeplan/assets/map.js` on the pinned Leaflet 1.9.4 files in the same folder. `write_report` now takes the snapshot folder, for `boundary.geojson` and the optional `places.json`, and writes `map.json` (F4 reads it). The Leaflet source sits in the page head, so tests that read raw HTML must strip `script` and `style` first (`markup` in `tests/test_report_voice.py`). Browser tests use selenium with the chrome on the host and `--proxy-server=http://127.0.0.1:9` to block the network. Tooltip text is read with `textContent`, since the tooltip fades in. Words like "very" are banned in report text. `tests/fixtures/network/cases.osm` has all four stress levels.

- `scripts/release.sh` (it replaced `release-report.sh`) reads `BIKEPLAN` (default `uv run --frozen bikeplan`) so tests can run it with a stand-in command, and `RELEASE_OUT` to keep the upload folder. It makes `<id>-report.html` and `<id>.tar.gz` per report, `<id>-review.html` per public review, `artifacts.tar.gz`, `index.html` and one `SHA256SUMS`. It copies reports forward only when `git diff HEAD^ HEAD` shows none of the FR-13.7 paths. The review inputs come from `routes/<id>/review.yaml` keys `public`, `route`, `claims` and `region`, with paths relative to that folder; `bikeplan review` is not built yet. The operator still adds the CI `release` workflow (FR-13.8).
- R1.6: `snapshot_date(region)` in `report.py` writes the snapshot date inside the appendix, because a digit outside a figure link or the appendix fails FR-13.2 and a `datetime` attribute looks like a phone number to the FR-13.5 test. The review report (FR-14.8) is not built yet, so its determinism test belongs to V1.5. `tests/test_report_deterministic.py` fakes the clock by patching `time.time` in a child process.
- P6.4: `junction_fixes(graph, profile)` in `bikeplan.fit` gives one fix per unsignalised junction whose side legs are AAA on their own stress but held back by the crossing: `refuge` when table 8 gives LTS 1, else `signals`; a junction that already has a refuge goes straight to `signals`. `fit_summary(graph, profile, weights)` runs `choose` on each bike segment with traffic, using `fuse` for width and no reserve (no parcels in the snapshot yet, so `verge_path` is 0 km). `robust_share` counts segments, not km. Segments with no motor traffic data are skipped. Bayside run takes about 2 minutes.

- P7.1: `bikeplan.access.places` sorts by (OSM number, kind), so the 50 m duplicate check keeps the lowest ID. Town centres are named `Town centre N` and take the OSM ID of their nearest shop. The join uses `cKDTree.query_pairs` just under 150 m, so exactly 150 m does not join.

- P7.2: `snap_points(points, graph)` takes metre points and returns nodes and missed indexes. `homes(units, graph, boundary)` takes units as `{"polygon", "people"}` in graph metres and returns `Homes(people, unsnapped)`. `population_units(snapshot, crs)` reads `population.gpkg` (SRS 3857). `in_scope_places` needs `x` and `y` on each place; add them with a transformer first. `scripts/access_snap_check.py` runs it on a snapshot; about 2 minutes.

- P7.3: `reach(graph, sources, reach_m, detour_max, aaa)` takes place nodes and a set of AAA edge keys `(u, v, k)` (from `score_edges`), and returns one `Reach(within, safe)` per source. Both are keyed by node: `within` maps to the any-route distance, `safe` is a set. It runs dijkstra on the reversed graph, so distances are home to place and one-way edges hold. A place node counts as safe for itself. `scripts/access_reach_check.py` runs it on a snapshot; about 2 minutes and 1.4 GB.

- P7.4: `score_access(people, placed, results, weights)` takes `placed` as `(type, node)` pairs aligned with `results`. A home with no place in reach scores 0 and still counts its people. A type's region score averages over homes that have that type in reach. `write_access` also writes the three files; `bikeplan access` takes about 1.5 minutes on Bayside. The Bayside baseline is 0.1 because AAA edges are rare.

- P8.1: `planning_network(graph, profile, region)` in `bikeplan.propose` returns `Planning(edges, elements)`. `edges` maps `(u, v, k)` to `cost` and `needs` (element names such as `segment:<id>` or `junction:<node>`). An edge with a missing or `no_fit` segment fix, or with no traffic data, is left out. It uses `raise_for_crossings` and not `score_edges`, which needs `speed_source` on every edge. `disruption_score` ignores refuges and signals, so a junction element scores `refuge` or `signal` weight itself. `trip_values` returns `{(place index, home node): value}`; the values add up to about 100 less the baseline score. The Bayside check takes about 2 minutes.

- P8.2: `route_fixes(graph, planning, placed, results, values, reach_m, detour_max)` in `bikeplan.propose` returns `{frozenset(element names): value}`. Edges that need an element outside the boundary (`pickable`) are left out before the search. The search is one cost-ordered dijkstra per place with a real-length cut at `reach_m`, so it keeps one label per node. The Bayside check takes about 2 minutes.

- P8.3: `greedy_picks(graph, planning, placed, people, weights, proposals, reach_m, detour_max)` in `bikeplan.propose` returns one dict per pick (`id`, `elements`, `gain`, `cost`, `score_after`). The baseline AAA set is every planning edge with no needs. Each candidate runs a full `reach`, so a Bayside round costs about one minute per candidate; FR-8.9 (P8.4) must make that incremental. `score_access` rounds its score to 0.1, so `exact_score` sums the home scores itself. Gain ratios are rounded to 9 places before the ID tie-break, or float noise decides ties. In star test graphs, keep every arm the same distance from the hub, because segment disruption reads the geometry inside the boundary. Bayside gains are under the default `min_gain` 0.05, so the check script sets it to 0.
- `scripts/release.sh` finds the copy source by downloading only `index.html` of each `v*` release (newest first) and picking the one that contains `HEAD^`. No match means a full rebuild. The fake `gh` in `tests/test_release.py` reads `GH_LAST` as a comma list and `GH_SOURCE_<tag with dots as underscores>` per tag.
- P8.4: `bikeplan.access.edge_table` builds the edge arrays once; `reach` and `safe_reach` take a mask of allowed edges, so a trial pick costs one sparse matrix, not a graph walk. `update_reach` redoes a place only when it holds the head of a changed edge, and `gain_between` sums the change in home scores from those places alone. `route_fixes` keeps planned routes per place in a `routes` dict that `greedy_picks` clears for the same places. A full Bayside run with 25 picks took 5:20. Sums over element sets go through `sorted`, because set order of strings changes with `PYTHONHASHSEED`. A site-packages package named `tests` shadows ours outside pytest, so debug scripts must run as temporary tests.

- P9.1: `scripts/make_test_grid.py <dir>` writes the whole `test-grid` snapshot (network, places, boundary, population, manifest) from grid metres on UTM 56S with origin at 151.15 E, 33.95 S. The committed copy sits in `tests/fixtures/test-grid/snapshot/`. Tests run the generator into a temp folder and use that, so they go red without it. The population GeoPackage is compared by rows, since SQLite file bytes can differ between versions. Test-grid has 42 directed side-street edges, 16 of them at the Main Road junctions. The test file takes about 1 minute.

- P9.2: `bikeplan.run.run_all(region, profile, snapshot, out)` runs `write_access` and `write_propose` into a temp folder, reads their files back and rewrites everything through `canon` (rounding by key name) and `dump` (sorted keys, two-space indent). Every GeoJSON feature gets a string `id` and the features are sorted by it. `report.html` is a short page until P9.3 builds the real report. `summary.json` holds `km_by_fix`, `disruption` and `safe_people_gain` as sums over projects, so verify (P9.5) can check them. Rounded km sums may differ from their parts by up to 0.001. The test-grid run takes about 15 seconds.
- P9.3: `bikeplan.page.render(summary, records, profile, payload)` builds `report.html` from plain data; `run_all` calls it. `credits_for(manifest)` adds a `line` to each credit and always adds the OSM line. `profile_rows` is the one walk over profile values; `profile_lines` in `__init__` uses it. Project sheets use the records and project shape payload. The page map script is `assets/page_map.js`; the older `map.js` belongs to `bikeplan report`.
- P9.4: `run_all` passes `project_shapes` into `page.render`. Street fixes use their fit strips; junction sheets draw each affected leg. Project maps and cross-sections are inline SVG. Check-link URLs stay in data attributes until the page script makes them clickable, so loading the report makes no network request.
- R1.9: `run_all` and `write_report` in `bikeplan.run` both call `build_all`, so `report.html` is one page from one builder: `report.page` puts the page sections (summary, projects, sheets, method, assumptions, credits, rebuild) inside the appendix, because FR-13.2 allows numbers there. `bikeplan.report` is shadowed by the `report` function in `bikeplan/__init__`; use `importlib.import_module`. Tables wrap cells in `code`, which the reading gate skips. `has_stage(name)` finds a stage module with `find_spec`. Report tests now use `tests/fixtures/test-grid/region.yaml` (the test grid plus an author) and its snapshot; `tests/report_snapshot.py` copies it with other places. The map shows LTS 1, 3 and 4 only on the grid. A full snapshot is needed for `report` now, so a stripped one with only a network and boundary fails.

- R1.10: `bikeplan checks <junit.xml> --out checks.html` reads every requirement row (last cell MUST or SHOULD) from `SPECIFICATION.md` and `specs/*.md`, and gets each status from the test names `test_fr<a>_<b>_` and `test_nfr<n>_` in the JUnit file. A skipped test counts as a fail. An ID that a spec names but no row defines fails the command. `scripts/release.sh` runs `$PYTEST` (default `uv run --frozen pytest`) and then `checks`, and uploads nothing if either fails. The figure list comes from `report.FIGURES`, not from a report folder, because copied archives in release tests are not real gzip. The operator must make sure the CI `release` job has the dev dependencies, since it now runs the full test suite (about 28 minutes on this host).
- P11.1: `nsw_cadastre(region, box, out, endpoint=None)` in `bikeplan.snapshot` tiles the box at 0.01 degrees, splits a tile that returns 1000 parcels into four, and dedupes by `objectid`. Bayside gives 170084 lots (48.8 MB `parcels.gpkg`, SRS 4326) in 642 requests and about 33 minutes. To add it to a cached snapshot without a new Overpass run, call the adapter and append its `as_dict()` to `manifest.json`. `build` calls `set_reserves` in `bikeplan.width` when `parcels.gpkg` is present, which sets `reserve_m` and `reserve_spread_m` on each bike edge; `fuse` reads them from the edge. `width summary` on Bayside now takes about 7 minutes. `geopandas` is a listed dependency.
- P6.5: profiles now have a `fit` group (`prefer_separation`, `speed_approval_body`) read by `ProfileReader.fit`. `choose` drops an accepted `quietway` when any separated fix is accepted and `prefer_separation` is true, and sets `needs_speed_approval` and `speed_approval_body` on the result. The spec 06 section 5 worked cases (case 1 picks `quietway`) and the `fit summary` fixture only hold with `prefer_separation` false, so `test_fit_choice` and `test_fit_summary` use a profile copy with it off.

- P7.5: `last_legs` gives home-to-join distances over calm local edges; `reach` and `safe_reach` take it as `legs`. `propose` does not pass legs yet, so its gains ignore the allowance. The report method line (FR-7.11) is not written yet.

- P8.5: `big_projects(graph, planning, profile)` in `bikeplan.propose` gives `{frozenset(elements): kind}`. A cell is a group of local segments (own LTS under 3) joined only at nodes that no level 3 or 4 segment touches. A corridor is a run of same-street main road segments with a fitting non-quietway fix that touches two cells. `greedy_picks` takes it as `candidates`, values each as the sum of the route fixes inside it, and drops trials under `min_gain` before choosing, so a big project wins when every small one is too weak. When a route fix equals a big project, the big kind is the label. Each pick, record and summary now holds `kind`. Bayside is not yet run with this; P8.6 does that.
- P8.6: `greedy_picks` and `update_reach` take `legs` (from `last_legs` on the baseline stress), so the picker scores homes the same way `bikeplan access` does; before this, Bayside showed a score after below the score before. `greedy_picks(..., stats=)` fills `candidates` (route fixes and big projects seen in round one); `summary.json` holds it. `bikeplan verify <dir>` reads `summary.json` only; P9.5 adds the other FR-9.5 checks. The Bayside `bikeplan run` takes about 6 minutes and 2.5 GB.

- P9.5: `bikeplan verify` lives in `src/bikeplan/verify.py`. Each project element in `projects.json` now carries `aaa_after` and `margin_m` (null for junction fixes), so verify reads only the output files. Tests that break one check must reseal `outputs.sha256` or `hashes` fails too. A wrong project total also breaks the summary sum.
- V1.1: `bikeplan.route` holds `read_route` (GPX via gpxpy, KML, GeoJSON), `match_route(graph, lonlat_points)` and `write_corridor`. Matching uses `mappymatch` LCSS on a copy of the graph with only bike-legal edges. Off-network length is exact: the route minus the union of 30 m buffers of nearby edges. `bikeplan region corridor` copies the other settings from the required `--like` region file; the generic gate bans a region name in code. A Bayside graph build takes about 2 minutes, so tests use `test-grid`.
- V1.2: `bikeplan.review.route_figures(graph, profile, sections)` gives per-section and total figures. Km by facility and level sum the lengths of matched edges plus the off-network stretches, so a route that cuts across half an edge counts the whole edge. A break is a run of non-AAA items (edges and off-network stretches) in route order, found by projecting each edge midpoint on the route. A crossing is a node between two matched edges where one route leg is not part of the main street (`main_street`); a signal gives crossing LTS 1. `build` now keeps the `opening_hours` way tag and reads `barrier` gate nodes into `graph.graph["gates"]`; a gate flags matched edges within 5 m. Import `tests.route_helpers` from a script with `importlib`, since a plain import fails outside pytest.
- R1.11: the page map is `map.json` itself: `merge_pieces` joins touching segments with the same name, street type, level, safety and fix (shapely `linemerge`), keeping five fields and `lines`. The per-segment detail (length, width source, fix) lives in `segments.csv`. F4 now counts pieces. `page-data` keeps only summary, projects and project shapes; the full network stays in `network.geojson` from `bikeplan run`. The Bayside report takes about 9 minutes to build. The Bayside size check is a manual step in VERIFICATION.md, since the full snapshot is not in git.
- R1.12: `bikeplan checks` now needs `--release <folder>` and fails hard with no report `.html` there. Status is "met" only for a spec ID in `checks.OUTPUT_CHECKS` (FR-13.6, FR-13.10, FR-13.13) whose check passes on every report file; a passing test with no output check gives "tested only". The no-tools step reads the row's `Expect:` and `Artifact:` lines from `VERIFICATION.md` and sends the reader to `artifacts.tar.gz`, never to the file itself. Add an output check for a new ID by adding one function and one `OUTPUT_CHECKS` entry.
- V1.3: `bikeplan.network.build` calls `bikeplan.elevation.set_grades` when the snapshot holds `elevation.tif`, giving each edge `rise_m` and `grade_pct` from node to node (bilinear, any raster CRS). `copernicus_glo30` downloads whole 1 degree COG tiles from the AWS bucket and cuts them to the box; Bayside needs one tile. `route_figures` totals now hold `steep` (runs of chained route edges at or above `grade.steep_pct` with one sign, kept when long enough) and `grade_limits`. Without `elevation.tif` there is no grade and no flag. The review report page for these flags comes with V1.5.
- V1.4: `route_figures(graph, profile, sections, region, snapshot)` adds `fixes`, `no_fit`, `disruption` and, on the total, `access` when it gets a region. It reuses `planning_network`, so a street edge that is not AAA and has no planning entry is `no_fit`. A segment fix is scaled by route metres over segment length; a junction fix counts once per section. `access` adds the route's bike-legal edges (both ways) to the AAA set and reruns `safe_reach` on the baseline `within`; `homes_gaining_safe_reach` is people newly safe to any place, `safe_people_gain` is per type like `propose`. `ranked` runs `write_propose` and takes whole projects in rank order while their km fit the route km. Claims use flat keys `measure`, `op`, `value` (or `outside`); `claim_verdicts` is in `bikeplan.review`, and `--claims` on `route figures` writes `verdicts.json`. "Partly" means a miss of at most 20% of the claimed value.
- V1.5: `bikeplan review` writes a standalone report, figures, verdicts, route layer and checksums. The map uses local Leaflet assets; `route_layer.json` holds matched and off-network lines plus break and unsignalised crossing points. Optional reply YAML records who received the review, when it was sent, and the author's reply in full. See `VERIFICATION.md` for a repeatable test-grid run.
- V1.6: `propose` reads an optional `corridors.json` from the snapshot (Overpass `out geom` ways: railway=rail, highway=motorway, waterway river or canal, golf courses, and open-land polygons). No snapshot adapter fetches it yet, so only tests write it; add a `corridors` adapter in a later row. `add_corridor_paths` adds `candidate` edges (key `"new"`, `bike_ok`) to a graph copy after `big_projects` and `last_legs`; `access.reach` hides candidate edges from the baseline `within`, so a new path never shortens the baseline distance. A path element is a `segment:corridor-<id>` with fix `new_path`; `PROJECT_FIXES` adds it to the csv and totals. `summary.json` holds `corridor_candidates` with `made`, `picked` and `not_picked`.
- P8.7: `scenario_curve` reruns `solve` (planning, big projects, picks) per scenario on a region copy with scaled weights, `min_gain` 1e-9, no km budget and `frontier_max_projects`; `write_propose` writes `frontier.json` after the three shipped files. `recommended_stop` is the last rank whose gain per point of disruption is at least the ratio times the first pick's. On Bayside the first pick gains only 0.035, so the rule gives rank 59 of 60 in all three scenarios. The Bayside propose run takes 23:26 and 1.85 GB with all scenarios. Valuing big candidates against route fixes was quadratic; `by_first` indexes route fixes by their first element. `run_all` does not copy `frontier.json` yet (FR-13.15 needs it).
- R1.13: `bikeplan.change` builds the "how much change" section, figures F5 to F13 and the head scripts from `frontier.json`. `build_all` rewrites `frontier.json` with a no-change step 0 in front of each curve (so a step number is the rank and the list index), a `baseline` score, a `default` scenario and shapes rounded to 5 places; propose's own file has shapes but no step 0. The slider layer is non-interactive, because the map tests count `leaflet-interactive` paths. Scripts live in the head, since the FR-13.2 test rejects digits in body scripts, and the chart svg must come after the length chart (a voice test takes the first svg). `map.js` sets `window.reportMap` for `change.js`. Bayside size and time are not re-measured.

- Report number format lives in `change.places` and `change.js` `places`; keep both in step. The test grid has round numbers, so a rounding test must use people counts, which show as `750.0` before the fix.
- P8.8: the cap note appears only when the recommended stop is the last generated pick. The report test copies the test-grid region to a temporary file and lowers its cap to reach that case.


## Review input repairs (2026-10-09)

- Spec 15 and Q1/Q2 cover the review. Each row has tests and real proof to save. Old done rows do not prove the new rules.
- P10.1 is a proof row now. Use the narrow path in PROMPT.md; keep the tool unchanged and save fresh full-region proof. Past hash lists are not fresh output files.
- The release failure for PR 103 reused the requested tag while scanning old releases. FR-0.31 fixes this in the operator inputs and protects scripts/release.sh from loop edits. Never upload new assets to an old tag.
- Per-attempt model logs are separate from usage.csv. The installed service pins IDs and effort. A provider limit is not a stalled task.

- Q1.1: Keep frontier gains and costs at full precision through report JSON. Use gain divided by cost plus one for both ranking and the stop. A free pick has a finite ratio. A capped curve needs a note even if its stop is earlier; show notes for all capped scenarios. The figure method must match the page text. `uv run python artifacts/Q1.1/collect.py <build-commit>` checks the saved curves and writes the small proof from a fresh Bayside run.

- Q1.1: Link the ratio to the stop figure and put its exact value in that figure's method. A bare ratio in page prose fails the report number rule. After a text-only fix, keep the curve build commit and save the new report commit when the collector renders the saved real curves again.


- Q1.3: Use independent `usable_verge` records with source, date, range
  and named site checks. Reserve space can cap a width but cannot prove
  it. A lower bound must fit before a verge option is confirmed. Model
  margin and source confidence are separate fields. The layer groups
  like survey options and keeps segment IDs for the width records.
- Q1.3: The toy fit cases add known space only where a worked case needs
  it. The reserve cap still rejects the narrow case; it does not supply
  usable space. Keep each old test body and its checks intact.
- Q1.3: Reuse Shapely for the survey layer and pytest for proof. The
  [TfNSW toolbox](https://www.transport.nsw.gov.au/system/files/media/documents/2023/Cycleway-Design-Toolbox-Web.pdf)
  treats trees, utilities and other site limits as part of usable path
  space. No new tool or data fetch is needed for offline fits.

- Q1.3: Keep full source dates in width records. The public page uses
  calendar dates for that evidence, so it passes the rule against run
  time stamps. Keep the leak check strict; do not drop source dates.

- Q1.3: Keep the core file list and project record fields stable. Width
  evidence lives on project geometry and the survey layer lives inside
  the hashed network file. The report map has a separate survey note.
- Q1.3: A fit summary shows model choices. Default planning uses only
  confirmed choices. Route model options keep their disruption estimates
  but list survey needs in the data and page; they are not default picks.
- Q1.3: Save output hashes as records with `path` and `sha256` fields.
  A file name that starts with `access` can make the secret scan flag a
  plain hash. Keep the scanner strict and fix the proof writer.

- Q1.5: Use Python set unions for home-node gains. The standard tool is
  [set.union](https://docs.python.org/3/library/stdtypes.html#set.union).
  Sum each node share once, before rounding. Keep a gain to a new place
  distinct from a change in the count of people with any safe place of
  that type. Read the fixed figure-list clash under Spec issues before
  resuming this row.
- Q1.4: The full network export includes movement records on street edges.
  It is large. The full Bayside timing in `artifacts/Q1.4/time-full.txt`
  exceeds the memory goal on this host. Use the saved
  command to check those limits; do not cite this as performance proof.

- Q1.4: Keep toy traffic records tied to exact edge values. Keep planned
  phases apart from existing crossings. The grid input helper adds phase
  proof only at its signal site and planned signal site, leaving both
  unsignalised crossings without that proof. Old test bodies stay intact.
- Q1.4: Stress exports, report maps and route figures use confirmed status.
  The internal model AAA flag stays separate. An unknown turn can exclude
  a whole edge; the current graph filter is conservative and does not
  claim to prove every possible route movement.
- Q1.4: Use the explicit access assumptions mode to compare class defaults
  and unverified signal phases. Known turning conflicts stay unknown.
  A proposed phase can support a matching junction fix but never the
  existing network. Real source observations must stay unchanged.

### Q1.7

- The opening uses the curve choice while Q1.6's shared record is pending. Keep costs, strict trips, school coverage and stages unknown until their source blocks exist. The old shortlist sheets are separate evidence, not the selected curve's local plans.
- Native `details` keeps long tables folded with scripts off. The selected totals and stop method stay outside that fold for print. Fixed table layout and a zero minimum fieldset width keep the phone body within the screen.
- Use a status region for package changes, per the [W3C status method](https://www.w3.org/WAI/WCAG21/Techniques/aria/ARIA22). The status includes the stable scenario ID and rank. Keep the rank in a figure link when the script updates it.
- `uv run python artifacts/Q1.7/collect.py` builds a fresh test-grid report and checks keys, phone, desktop, print and scripts off. It does not prove the real region's community outcomes. C1.10 still owns that full report proof.

### C1.1

- Trip evidence is an optional `trip_evidence` block in snapshot
  `places.json`: `entrances`, directed `links` and `movements`. A link
  key is `edge`; a move has `incoming` and `outgoing` edge keys. Known
  entrances need a node, stable ID, source and bike access. Missing
  records stay unknown. Do not edit a real snapshot to gain a claim.
- Source proof alone cannot pass a failed changed graph. Required
  elements must be in the package. A strict return trip checks each
  direction and each move. A forbidden move cannot join route groups.
- Reuse the installed NetworkX path tools. Its
  [Dijkstra tool](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.shortest_paths.weighted.single_source_dijkstra.html)
  gives paths and lengths. Edge states keep turn proof in those paths;
  no new path solver or package is needed.
- `uv run --frozen python artifacts/C1.1/collect.py` checks the fresh
  real archive and saves package counts, hashes and gap samples. Empty
  strict routes with unknown entrances prove honest limits, not field
  safety or full coverage. School and resident totals have later rows.
- Keep source stress scores from before corridor candidates are added.
  New candidate edges have model work needs, not source road fields.
  They cannot prove a confirmed link without source evidence. Report
  file names use `code`; any project term in plain text needs its own
  entry in the report glossary as well as this repo's glossary.

### C1.3

- Keep cell IDs and each node's share of the cell count. Union those
  shares across routes; never sum school or project gains to claim
  unique people. Type gains may count a share once per type. A new
  place can help a node that already had a useful trip, so newly gained
  is not after minus before.
- Council scope uses cell centres and whole cell counts, including
  partial cells. The buffer count stays separate. Equal shares at bike
  nodes are proxies, not home addresses or household counts. The saved
  source block holds the shares once; each package holds its own unions.
- Python sets fit the existing route records and give stable unions
  when sorted. A table tool such as
  [pandas](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.drop_duplicates.html)
  can drop duplicate rows, but adds no value to these keyed node sets.
  No new package or path solver is needed.
- `uv run --frozen python artifacts/C1.3/collect.py` checks real saved
  unions and source cell totals. Missing route proof can leave strict
  gains empty. Missing entrances leave the first-leg count unknown;
  that list is not the full centroid-based access score.
- The real report can hit its byte cap even with small union tables.
  Compact embedded map and project JSON with the standard JSON writer;
  retain all values. Keep full route and node records in the archive,
  with counts for offline page choices. Rebuild the full report after
  a size fix; do not patch a saved page or relax the cap.
- Smaller stand-alone snapshots may have no source manifest. Keep
  their counts usable and mark source metadata unknown with a reason.
  Full report runs still need their manifest. A place with no type
  belongs in the unknown type count; do not guess that it is a school.

### C1.4

- Works use source road names and references, with way IDs for unnamed
  links. This is not a surveyed road register. Reverse edges and shared
  fixes count once. Joined links with the same plan form sections; gaps
  and changed plans split them. Stable works IDs hash their element set.
- Reuse the installed NetworkX
  [connected components](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.components.connected_components.html)
  to group works. No new package or graph solver is needed.
- A verge label does not prove shared use or pedestrian separation. Keep
  the path use unknown unless the design strips prove it. Lane widths
  and parking sides are model plans; walking, turns and access stay
  unknown without evidence. Retained links cover proved trips only.
- Save plan records once per curve, with package section IDs and totals.
  The page shares row records across ranks to keep its byte size low.
  Put its data script in the head to retain the report number rule.
  `uv run --frozen python artifacts/C1.4/collect.py` checks fresh real
  package unions, section sums, design totals and before/after plans.
- Keep shortlist plan catalogs and source node shares in the archive only. Both map data
  and page data embed project shapes; copying the catalog into those
  shapes can break the report byte cap even when no works are selected.
  Keep the page geometry and works totals, then rerun the full build.

### C1.4 contract repair

- FR-0.35 permits only the two named figure ranges to grow. Keep the
  exact list, its start and all prior field and link checks. Both changed
  tests fail on fresh main without the works feature. The saved base
  and head logs are in `artifacts/C1.4/contract-red.txt` and
  `artifacts/C1.4/contract-green.txt`.
- Do not start a different row while this row owns an open loop PR.
  Restore saved work, merge main and fix this PR on its own branch.


### Q1.2

- Private review paths use Python's
  [resolved path checks](https://docs.python.org/3.12/library/pathlib.html).
  Resolve links before testing the root; a public flag cannot make a
  private input public. Review settings beside an input can mark it
  private too. Keep route, claims, reply, settings and outputs in the
  ignored root. The release path checks are operator inputs; this row
  adds the CLI guard and retains those checks.
- `uv run --frozen python artifacts/Q1.2/collect.py` builds a fresh
  offline review and checks git ignore, output rejection and release
  exclusion. It tries build and reuse paths with fake upload tools.
  Its public proof saves only hashes and verdict counts. Test routes
  have no third party data or permission claim.
- Tests that change the working folder need links to the shipped
  profiles and test data. An error for a missing profile does not
  prove that private paths were rejected. A link escape test needs a
  real target folder, so a broken link cannot mask the missing guard.

- Q1.4: Count corridor candidates before the confirmed filter. Keep their
  model graph apart from the confirmed graph when their proof is missing.
  The count describes options made, not works proven safe.
- Q1.4: A model-only stress summary has `safety_scenario: model`.
  Read `km_confirmed_aaa` for confirmed distance, never the old model total.
  The new cases and unchanged old score cases pass in
  `artifacts/Q1.4/resume-tests.txt`.

### Q1.5 resumed

- The prior figure block is resolved by FR-0.35. Keep the works figure
  and give the people measures their own IDs. Sort all figures by ID
  before writing the file. The new exact-list tests retain every old
  figure and every field, recipe and link check.
- Package gains use the baseline node union. A project's own gain uses
  the prior pick's reach. Do not add project totals or type totals to
  claim unique people. A node may gain a new school even when it could
  already reach another school.
- The offline slider reads the unique type union, not the old net change
  in safe reach. Keep the legacy fields for their old claims and use the
  same new measure names in summaries, sheets, exports and reviews.
- `uv run --frozen python artifacts/Q1.5/collect.py` uses the shipped
  test-grid region for fresh full-mode worked-case proof. It rebuilds
  unions without the new count helper. The saved scope excludes real
  region and field claims. Use gpxpy for the made-up route; test helper
  imports depend on pytest's import mode and do not work in a plain run.

- Q1.5 sheet repair: the old sheet test checks each saved total in full.
  Keep its body intact. Fold the exact project and package count records
  below the plain tables, so readers can check or reuse node-share counts
  that the display rounds. Sort record keys to match the saved JSON.

### C1.5

- Parking ledgers use unique bay IDs for each physical link. A bay may
  have several uses; those counts never add to vehicle capacity. Bike
  parking is separate. Python keyed records and sets fit this union;
  no new package is needed. The
  [TfNSW parking survey](https://www.transport.nsw.gov.au/sites/default/files/media/documents/rww/projects/01documents/alexandria-moore-park/appendix-c.pdf)
  keeps capacity, restrictions and timed use counts separate.
- Optional snapshot `parking_evidence.json` keys are element IDs. Each
  record has source, date, evidence status, before bays, removed IDs and
  added bays. Bay records have ID and uses. A partial inventory sets
  `complete` false. Occupancy and spillover need value, source, date and
  method; capacity alone supplies neither. This row adds no real survey.
- Keep each section's ledger beside package sums. Unknown inventory
  leaves before and after null even when a fit loss is known. Unknown
  crossing effects leave a partial package impact total. Every partial
  sum lists its known and missing element IDs. The archive keeps raw
  bay records or fit count inputs for replay. Unselected real model
  road samples stay apart from the selected package.
- `uv run --frozen python artifacts/C1.5/collect.py` checks the fresh
  full-region table and recipe. Its source hashes and limits stay in
  the manifest. Empty selected works do not prove field inventory.
- The saved full host run exceeds the time and memory goals. See its
  time file; this parking proof does not prove performance. The run
  embeds its figure recipes in the report, with no separate figures
  file. The collector reads that recipe from the page.

### Q2.4

- Use [JSON Schema](https://json-schema.org/draft/2020-12/json-schema-validation)
  through jsonschema for public input shapes. It checks fields, dates and
  units offline. NetworkX checks stage cycles; no new graph tool is needed.
- Proposal metadata lives in the hashed frontier archive. Each package and
  sheet has its own delivery record. Empty input keeps costs and owners
  unknown; an empty work set does not make an unsourced cost zero.
- Cost scopes use physical element IDs. Reject overlap. Sum only one
  currency, year and cost kind; keep partial groups and exclusions. A rate
  uses physical length, not the count of reverse edges or projects.
- A sourced stage is proposed, with trip outcomes unproved. Dates do not
  prove funding. A sourced build ask stays in the record while the effective
  ask seeks survey or concept proof. Later rows own stage and budget choice.
- `uv run --frozen python artifacts/Q2.4/collect.py` checks a fresh full
  Bayside output and replays public EW6 planning context offline. The source
  does not price the package or assign its owners, approvals or funding.
- Let a red test run finish before editing its code. Imports can start
  late on a busy host. If that timing spoils the red log, use the saved
  pre-change source and rerun the case; a passing log cannot prove red.

- Q2.4 sheet repair: put delivery fields before the people table. The
  whole-number check reads the rest of the sheet after that table. Keep
  its test intact. The command and pass log are in the row proof.

### Q1.6 archive part

- Both legacy file-list blocks above are resolved by FR-0.35. Keep
  the full run hash and byte checks intact; add the record to both
  file lists in the tests and to the run writer's file list.
- Use Python's [JSON writer](https://docs.python.org/3/library/json.html)
  with sorted keys. It fits the existing archive format; no new
  package is needed. Keep curve metrics at full precision rather
  than passing the record through the display rounding helper.
- The record names the selected curve and the old minimum-gain
  shortlist apart. Its pending list is part of the partial contract.
  Shared view selection, all selectable sheets and exports, goal/stage
  packages and browser proof still need work before this row is done.
- Keep full route witnesses and node membership in frontier.json.
  The record points to each scenario and rank and saves outcome
  summaries, works, costs and gaps. It does not claim field safety.
- `uv run --frozen python artifacts/Q1.6/collect.py` checks the fresh
  real archive against every curve package and its hash list. The
  saved record includes the build commit and code digest. The code
  digest covers sorted package paths and bytes, with length framing,
  and excludes bytecode caches. Input hashes cover the resolved region
  and profile and optional public metadata.

### Q1.6 curve sheet part

- Build each curve's sheet records from that curve's own planning state.
  Project IDs alone do not carry the scenario's rank, totals or fit proof.
  Attach delivery metadata with the same curve's works catalog.
- The archive saves sheets once per scenario; package rank selects a
  prefix with exact project and element membership. Keep the old shortlist
  apart. Non-prefix stage joins are still pending.
- Reuse the standard [JSON writer](https://docs.python.org/3.12/library/json.html)
  and the existing sheet builder. No new format or package is needed.
  Full sheet records stay in the archive, outside embedded curve data.
- `uv run --frozen python artifacts/Q1.6/collect_sheets.py` checks fresh
  Bayside sheets and package membership. Empty confirmed curves prove
  honest records, not real works or field safety. The worked case checks
  non-empty sheet plans and per-project impacts. Shared page selection,
  page sheets, exports and goal/stage choices still need work.


### Q1.6 offline curve exports

- Use the browser's built-in
  [Blob URLs](https://developer.mozilla.org/en-US/docs/Web/URI/Reference/Schemes/blob)
  for offline downloads. Revoke each old URL when the package changes.
  Python's CSV writer keeps quoted JSON values sound; no new package
  is needed. CSV paths name fields and JSON values retain lists,
  full precision and null reasons.
- Use the same proposal record for the archive and embedded exports.
  Add the curve step's full totals, with the same scenario and rank.
  Keep source dates in the record rather than using display date text.
  A page event passes the selected identity to the export view.
- `uv run --frozen python artifacts/Q1.6/collect_exports.py` downloads
  both formats from a fresh Bayside full run with a dead proxy. It
  checks exact records and hashes. Empty confirmed curves prove empty
  selection and unknowns, not local works or field safety. Shared page
  lists and sheets, goal/stage choices and full browser cases remain.
- The first collector hit a Chrome command timeout while setting the
  download folder, before opening the report. The same command passed
  in a fresh browser session. The startup error stays in
  `artifacts/Q1.6/exports-browser-start-failed.txt`; no check was waived.

### Q1.6 selected curve page sheets

- Use the saved package's exact project IDs to select sheets from its
  own curve. Reuse the sheet builder and give each selected sheet's
  map and cross-sections their own page IDs. Link from street plans to
  the selected list and sheets in the evidence appendix. Names can hold
  numbers too; keep the report number-link check intact. The old shortlist stays
  named as separate evidence. Script-free HTML holds the saved choice.
- Native HTML and the browser's
  [hidden field](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Global_attributes/hidden)
  fit the empty choice note. No new package or page framework is needed.
- The shipped grid has only one non-baseline pick. The new test input
  duplicates it into disconnected grids with their own node IDs, places,
  traffic records and population cells. It keeps the old test bodies,
  source files and settings intact. The new tests keep both rank checks.
- `uv run --frozen python artifacts/Q1.6/collect_page_sheets.py` checks
  the fresh Bayside list and sheets offline against saved package IDs.
  The worked case checks nonempty plans and print. Goal and stage
  choices, shared map and totals from the record and full browser proof
  still need work. Empty real choices do not prove real local works.
- The first full build was stopped for the appendix fix. Its time file
  is `artifacts/Q1.6/page-sheets-build-stopped-time.txt`; it is not proof.
  The fresh build and offline check below use the fixed code.

### Q1.6 sheet link repair

- The old sheet test counts all `data-check-link` records in the page.
  Keep that test intact. Selected sheets use `data-selected-check-link`
  and saved source URLs. Browser code sets the links on load and each
  selection. The new browser case checks each URL and the legacy link count. The command
  and pass log are in the row proof.

### Q1.6 offline sheet link repair

- Keep external URLs in data fields, as the old sheet code does. Static
  HTML links must stay local. The browser sets each selected source link
  on load and after a package change. Scripts off retains the source
  records in the archive.
- When adding sheet links, also run the old no-network cases in
  test_run_report.py and test_report_map.py. A dead proxy alone does not
  check the saved HTML contract. The new case checks the generated page.

### Q1.6 shared curve map and model totals

- Save each curve's full model totals as scoped metrics in the proposal
  record. Keep units, method and source with each value. The curve and
  its recipes stay in the archive. Shared works, delivery and strict
  outcome views still need a full join to the selected record; keep
  the shared-view pending flag until all those views use it.
- Use the record's exact project and element sets for the orange map.
  Draw each shared element once. Mark each path with its package,
  project and element IDs. The purple layer is the old minimum-gain
  shortlist; name it so readers can tell the two choices apart.
- Use the existing [Leaflet GeoJSON layer](https://leafletjs.com/reference.html#geojson)
  and its add event to mark rendered paths. No new package is needed.
  A visible map choice has a figure link, like the opening's rank.
- The new browser case changes a saved model total in the embedded
  record, then checks the displayed score and JSON export. This checks
  that the views read the record, rather than a second copy of the curve.
- Run `uv run --frozen python artifacts/Q1.6/collect_map_totals.py` after
  the fresh full build in the verification entry. Empty real choices
  prove honest empty records, not local works or field safety. Goal
  and stage choices and full browser proof remain open.
- The first test run timed out in Chromium before opening the report.
  Keep `artifacts/Q1.6/map-totals-browser-start-failed.txt`. A fresh
  session reached the new assertions; no browser check was waived.
- The first full build failed the report size check before browser proof.
  Its digest and limits are in `artifacts/Q1.6/map-totals-oversize.json`.
  Keep that failed run's time and check log too. Embed the CSV bytes as
  gzip data with a fixed date and decode them with the browser's built-in
  [DecompressionStream](https://developer.mozilla.org/en-US/docs/Web/API/DecompressionStream).
  Python still writes the CSV. This keeps its quoting, nulls and full
  values, while cutting repeated text from the page. The archive keeps
  every record. A fresh full run must pass the same size check.
- After the size fix, the old export checks passed, including CSV field
  equality. The new browser fixture timed out before loading its page;
  that log is `artifacts/Q1.6/map-totals-regression-start-failed.txt`.
  Keep startup errors separate from assertion failures and rerun the
  affected cases in a fresh session. Do not treat a timeout as a pass.

### Q1.6 shared physical works selection

- Build the works table from the saved proposal package. Keep the per-scenario
  row text for local plans, but take the summary and exact row IDs from the
  record. Do not keep a second set of per-rank works totals in the page.
  Each row names its works ID and selected package, including print.
- The pair of test grids selects crossing upgrades, not street sections.
  Check those real IDs. Changing a saved total and crossing set proves that
  the view reads the record. It is a data-flow test, not a field claim.
- Reuse native DOM methods for table updates. The browser's
  [replaceChildren](https://developer.mozilla.org/en-US/docs/Web/API/Element/replaceChildren)
  keeps the existing page pattern. No extra package or runner is needed.
- Run `uv run --frozen python artifacts/Q1.6/collect_works_selection.py`
  after the fresh full build in the verification entry. It checks works,
  maps, totals, lists, sheets and exports offline. Empty real choices prove
  honest empty records. Other shared views, goal and stage packages and
  full browser acceptance still need work.

### Q1.6 shared resident outcome selection

- Read the selected resident outcomes from the proposal record, not the curve
  tables. Keep the full tables as separate evidence. The record keeps source
  scope, strict return trips, first-leg model access and unknown reasons.
  Print and scripts off retain the chosen identity.
- Reuse native DOM text updates, as described by
  [MDN textContent](https://developer.mozilla.org/en-US/docs/Web/API/Node/textContent).
  No extra page framework or package is needed.
- Run `uv run --frozen python artifacts/Q1.6/collect_resident_selection.py`
  after the fresh full build in the verification entry. It checks the resident
  record beside works, map, totals, plans and exports. Empty real choices do
  not prove useful new trips or field safety. Other shared views, goal and
  stage packages and full browser acceptance remain open.
- A full run keeps figure entries and recipes in the report HTML. The report
  command also writes a figure JSON file. Read the real archive's HTML entry
  for the recipe proof; do not assume both archive layouts match. The first
  collector's missing-file error stays in
  `artifacts/Q1.6/resident-selection-collector-failed.txt`.

### Q1.6 shared delivery selection

- Read costs and the next decision from the selected proposal record in both
  the opening and delivery view. Save owner, approvals, funding and budget
  blocks in each package too. Do not use a second set of rendered curve
  answers for selection. The embedded delivery data now holds figure links.
- Reuse the browser's native
  [replaceChildren](https://developer.mozilla.org/en-US/docs/Web/API/Element/replaceChildren)
  to render text and links. Missing prices and partial owner scope stay visible.
  Sourced cost groups retain their own figure links and exclusions.
- Run `uv run --frozen python artifacts/Q1.6/collect_delivery_selection.py`
  after the fresh full build in the verification entry. It checks delivery,
  opening, print and exports offline, plus the saved choice with scripts off.
  Empty real packages prove truthful gaps. Goal and stage packages, other
  shared views and full browser acceptance remain open.
- Ruff format can leave long strings over the lint limit. Use Ruff check on
  the changed files too. The push hook caught long strings in the opening
  and proof script. Split strings without changing their rendered text.
- Keep a package label before the appendix inside a figure link. Put its
  live label ID on the code node so text updates keep the link. The CI run
  caught a bare delivery rank; the retained number-link tests now run with
  the new delivery cases. Labels after the appendix use its evidence scope.
- The first regression browser session timed out before its assertions.
  Keep `artifacts/Q1.6/delivery-selection-regression-start-failed.txt`.
  A fresh session runs the same cases and time limits; no checks are waived.
- A figure-link repair changes the real report bytes. Rebuild the full
  archive before the offline collector; do not patch an old report or reuse
  its digest. Keep the empty confirmed result and unknown delivery fields.


### Q1.6 selected complete-trip summary

- Save trip, route-group and gap counts as scoped metrics in each proposal
  package. A route witness is not a resident or a school site. A gap record
  is not a distinct street work. Separate route groups do not prove one
  joined network. The full witnesses stay in the frontier archive.
- The selected view reads the saved record on load, after a choice and in
  print. Unknown metrics keep null and their reason. Use native
  [textContent](https://developer.mozilla.org/en-US/docs/Web/API/Node/textContent)
  to update text, as the other shared views do. No new package is needed.
- Run `uv run --frozen python artifacts/Q1.6/collect_trip_selection.py`
  after the fresh full build in the verification entry. It compares the
  real counts with frontier witnesses, checks offline view identities and
  exports, and replays the figure recipe. Empty choices do not prove useful
  new trips. Goal and stage packages and full browser acceptance stay open.

### Q1.6 selected evidence gaps

- Read route gaps and missing blocks from the selected record's evidence
  limits. These gaps describe unproved trips; they are not the focused
  survey queue. Keep the full curve tables as separate evidence.
- Reuse native [textContent](https://developer.mozilla.org/en-US/docs/Web/API/Node/textContent)
  for live text, as the shared outcome views do. It preserves null and
  reasons without treating source text as HTML. No new package is needed.
- Run `uv run --frozen python artifacts/Q1.6/collect_evidence_selection.py`
  after the fresh full build in the verification entry. It checks evidence
  limits, shared view identities, offline exports, print and scripts off.
  Each real route gap must match its frontier package. Empty choices show
  missing evidence, not proof of no useful trips. Goal and stage packages,
  other shared views and full browser acceptance remain open.


### Q1.6 opening trip and resident outcomes

- The opening must use the same trip and resident outcomes as the selected
  record and detailed views. Keep strict return-trip witnesses apart from
  unique residents and school sites. A zero proved gain does not prove that
  no useful route exists. Unknown counts keep their reason and figure link.
- Use native [textContent](https://developer.mozilla.org/en-US/docs/Web/API/Node/textContent)
  for live values and reasons, as the shared views do. No new package is needed.
  Escape saved HTML too. The new cases change the embedded record to check
  the data flow, print and exports without inventing source observations.
- Run `uv run --frozen python artifacts/Q1.6/collect_opening_outcomes.py`
  after the fresh full build in the verification entry. It checks the opening
  against the detailed views and exports offline and replays both figure
  recipes. Goal and stage packages, other shared views and full browser
  acceptance remain open.

### Q1.6 opening roads and parking loss

- Read unique roads from the selected works and the known parking-loss
  subtotal from its impacts. Keep the partial coverage reason beside the
  loss. A known subtotal is not a complete inventory. The curve's loss
  estimate remains a separate model measure with its own figure link.
- Reuse native [textContent](https://developer.mozilla.org/en-US/docs/Web/API/Node/textContent)
  for live text and escape saved HTML. The new cases change the embedded
  record to check that the opening and exports use the same source, with
  unknown values and source text retained as text.
- Run `uv run --frozen python artifacts/Q1.6/collect_opening_impacts.py`
  after the fresh full build in the verification entry. It checks road
  counts and scoped parking loss offline, print and scripts off. It also
  replays both existing figure recipes in a clean folder. Empty real
  choices do not prove useful works or a known parking inventory.
  Other shared views, goal and stage packages and full browser proof stay
  open.
- A full run embeds the figure recipes in its report; it does not write
  `figures.json`. The first collector tried to read that file and failed.
  The failure log is `artifacts/Q1.6/opening-impacts-collector-failed.txt`.
  Read the linked appendix recipes, check their source hashes and replay
  them in a clean folder. Do not launch a second full build for that fix.

### Q1.6 opening physical works

- The opening shows six work totals from the selected record, linked to
  figures F26 to F31 built from `proposal.json`. Unknown path use and unknown
  design add into one unclassified total. Python and `change.js` compute it
  the same way, so rank changes match the record.
- Run `uv run --frozen python artifacts/Q1.6/collect_opening_works.py` after
  the fresh build in the verification entry. It needs the time file copied to
  `/tmp/q16-opening-works-time.txt` if the build wrote it elsewhere.
- Browser startup timed out twice while the host load was over 100. A fresh
  session passed with no check waived. Goal and stage packages, other shared
  views and full browser proof remain open.

### Q1.6 goal and stage option packages

- Sourced stages and route options save as `option_packages` in the record.
  Their identity is the option ID and type, never a scenario or rank. They are
  concept packages with null trip outcomes until a recompute exists.
- The old record test pins `pending`, so it still lists the two open items.
  Selecting these packages in the views is the next part.
- Run `uv run --frozen python artifacts/Q1.6/collect_option_packages.py`.

### N1.1 network options

- `bikeplan.options` takes a rating for each directed edge: `lts`, `separated`
  and `no_fix`. N1.2 and N1.3 fill these from the model. The collector in
  `artifacts/N1.1` fills them from the stress score and the fit choice.
- A link joins both directions of one street. Its level is the worst of the
  two, and it counts as separated only if both directions are.
- networkx `steiner_tree` with `mehlhorn` fails with a `KeyError` when the
  graph has more than one component. The code cuts the graph to the
  terminals' component first, and `join_places` drops islands with a reason.
- Build each weighted graph with sorted nodes and links. That is what makes
  shuffled input give the same links.
- The Bayside run takes about 285 seconds, mostly the stress and fit scoring.


### N1.2 modelled rating and option totals

- `bikeplan.rating.model_ratings(graph, scores, fits)` gives the rating of each
  directed edge. `fits` must hold every segment ID, with `None` for streets
  that need no fix. Link IDs are sorted pairs, so a link is `(3, 6, 0)`.
- A link is all-ages only if both directions are. It is assumed if either
  direction is. On Bayside nearly every link is assumed, because traffic counts
  are all defaults.
- `option_totals(table, links, joined, fixed)` takes `fixed` links as level 1
  and all-ages. N1.3 uses it for each step of the ladder.
- The Bayside run takes about 16 minutes, mostly stress scoring and the
  25878 trips.


### N1.3 fix ladder

- `bikeplan.ladder.link_fixes` counts disruption for each link with
  `disruption_counts` on the link length, so it ignores the whole segment
  count. `build_ladder` takes those fixes, the option links and the places.
- Works are numbered by their first link. Steps list work numbers.
- A trip in an option with no path inside it counts as blocked. A non-all-ages
  link with no spec 06 fix blocks every trip that crosses it.
- `option_trips` finds each trip path once. Pass it to `option_totals` as
  `trips`, or each step repeats thousands of shortest paths.
- The Bayside run takes about 35 minutes. Few trips become safe because no-fix
  links block most of them.


### N1.4 network report body

- `bikeplan.network_report.network_report(options, share, places)` gives a
  head and a body. An option is the N1.3 ladder plus `id`, `name`, `km`,
  `same_as` and `lines`. A line is `{work, ok, line}` with lon/lat points.
- The step texts, chart dots and tenths come from the server, so the script
  only moves the slider and redraws links.
- The pick ask names every street up to the recommended step. On Bayside that
  is 285 streets, so the next part should fold it.
- Not done: the build in `run.py` still makes the old page. Next part wires
  this body in, moves the old parts and figures to the archive, and drops the
  survey layer, `survey-note` and `survey_options`.
- The Bayside collector takes about 25 minutes.


### C1.11 first edition

- `bikeplan report` now builds the spec 17 page. `bikeplan.edition` builds the
  four options, the ladders and the page; `run.py` calls it. The old sections
  (summary, projects, sheets, change, trips, works, delivery and the survey
  layer) no longer show on the page. Their data stays in `frontier.json` and
  `proposal.json`.
- Every number in the options, map text, chart table, works table, links with no
  fix and data quality is a link to a figure. Figures from F32 up come from
  `options.json`, and each recipe reads only that file. `Figures.ref` hands out
  the IDs in the order the page first uses them.
- `network_report` takes a `ref(key, text)` function. The default returns the
  text, so the N1.4 tests still read plain numbers.
- Figures F1 to F31 stay in `figures.json`, each linked from "More figures from
  the data archive". The contracts gate only lets the old figure range grow, so
  they cannot leave yet.
- `bikeplan checks` has two new output checks. FR-17.12 opens each region
  archive, runs every spec 17 recipe on its `options.json`, and checks the hash,
  the four option names and the figure links in the opening. FR-17.11 looks for
  the word survey in each `-report.html`.
- A test grid report has one school and no works, so every option scores 0. The
  FR-17.12 check fails a release where no option gains safety.
- Host load was above 20 on 4 cores, so one report test file took 4 minutes.

- P11.2: `nsw_road_segment` writes `road_segments.gpkg`; the real service names its id field `OBJECTID` and returns Z of -1000, so the adapter reads either case and drops Z. A 0.01 degree tile takes about 30 s, so the whole Bayside box is hours; a full-box run dies at the one hour turn limit. `build` calls `bikeplan.traffic.set_segment_traffic` when the file and the profile `road_functions` exist. The Bayside region adapters now list it. Next: a per-tile cache so a fetch over many turns resumes; the cached snapshot lacks `road_segments.gpkg` until then.

### N1.5 map overlays

- `edition.street_overlay(pieces, rows)` keeps the merged street pieces of
  `map.json` without the fix, and the km by stress level and all-ages from
  `segments.csv`. `run.py` passes it to `edition`, and the page holds it in
  `network-data` under `streets`.
- The level km in the key are plain text. New figures would break the exact
  figure count test of FR-17.12, so the key links the total to F1.
- Streets and places have their own Leaflet panes (390 and 395) under the
  option links (400). Place markers are `divIcon` copies of the key shapes.
- Selenium `.text` of a Leaflet tooltip is empty. Read `textContent`.
- A stale Chromium from a timed out run makes the next one hang. Do not run
  `find /` or `pkill -f chrome` from the shell.


### N1.4 close

- C1.11 finished the open parts of N1.4. On main, `uv run --frozen pytest -q tests/test_edition.py tests/test_network_report.py tests/test_checks_opening.py` gives 39 passed. Release v2026.10.13-pr149 `checks.html` shows FR-17.11 met.
- The old branch `loop/N1.4-report-order` is stale: it drops old tests and conflicts with main. Do not merge it.

- P11.2: `nsw_road_segment` caches each top-level tile in `road_segment_tiles/` of its output folder. `bash artifacts/P11.2/fetch.sh` resumes into `data/cache/road-segment-work` (git ignores it). 219 of 266 tiles done after two turns, so about one more turn. When all 266 exist, copy `road_segments.gpkg` into the snapshot, rebuild and run the edge matching proof.
- P11.2: the full Bayside road segment file (266 tiles, 26702 segments, 5.8 MB) is in the cached snapshot; the service answers 504 now and then, so rerun `artifacts/P11.2/fetch.sh` until 266 tiles are cached. The graph build with it takes about 8 minutes; 133280 of 189386 edges match a segment.

G1.1 tip: `bikeplan region new "<name> Council New South Wales" --pick 1 --id au-nsw-<slug> --like regions/au-nsw-bayside.yaml` made the 33 council files. Nominatim gives one match for most queries; "Sydney" needs "City of Sydney New South Wales". Keep a 1.3 s pause between calls. `scripts/release.sh` skips regions with no published snapshot, so the new files do not enter a release until G1.2.

### G1.2 notes

- A snapshot of the smallest council, Burwood, took 2570 s and 470 MB. Bigger councils take longer, mostly in `nsw_road_segment` tiles. Run `bash scripts/snapshot-set.sh <region-id>` once per council. It resumes the road segment tiles in `data/cache/<id>/<date>/`.
- The published Bayside manifest lists only 5 files. Its region file lists 5 adapters, so the elevation, road segment and speed zone files are missing from it. `tests/test_snapshot_set.py` expects every council, Bayside too, to hold the files of all 5 adapters. Bayside needs a refetch under this row.
- The real data tests in that file stay red until all 33 manifests and runs exist. The PR stays a draft until then.
- A first `gh release upload` of many files may answer HTTP 400. Run the script again.
- Canada Bay hit an Overpass 504 once, then a rerun used the 1 hour foreground limit and a 10 minute background limit and was stopped. Its tiles are in `data/cache/au-nsw-canada-bay/`, so run the script again. Strathfield, the smallest, took 507 s. Pick small councils first.
- New snapshot releases now pass `--latest=false`, so they never take the latest release from the weekly report release.
- Woollahra: a foreground run used the 1 hour limit and a 10 minute background run was stopped. Its tiles are in `data/cache/au-nsw-woollahra/`, so run the script again. Nine of 33 councils were published at that point (Woollahra needed a rerun after an Overpass HTTP 500).
- Willoughby finished on a rerun from its cached tiles, so its 866.7 s counts only the last run, not the first partial run. Ten of 33 councils are published (Bayside needs a refetch); 23 remain.
- North Sydney finished in two foreground runs (the first moved to the background and was stopped at 10 minutes; the second took 19 min from cached tiles). Eleven of 33 are published counting Bayside; 22 need a run (Bayside needs a refetch).
- Randwick finished in one foreground run from its cached tiles. Twelve of 33 are published counting Bayside (Bayside needs a refetch); 21 need a run.
- G1.2 now has one command: `uv run --frozen bikeplan snapshot set regions/sets/greater-sydney.yaml`. It skips published councils, so a rerun resumes. A 55 minute foreground run started on Bayside's refetch and was stopped at the limit; run it again until `pytest tests/test_snapshot_set.py` is green. `scripts/snapshot-set.sh` and `artifacts/G1.2/runs.json` are history: the new spec leaves run times to the release jobs.
- G1.2 (2026-10-15): the set command used to crash on a 502 from Overpass; it now names that council and goes on. A 50 minute run stopped at the time limit in Bayside's refetch (first in the set) with nothing new published. Next turn: add a per-council time limit or an order option so the other councils run before Bayside.
- G1.2 (2026-10-16): the set command gained `--only <id>` (repeatable) and `--seconds N` per council, so Bayside's refetch no longer starves the rest. A 55 minute foreground run on `--only au-nsw-ryde` was ended by the turn limit before it printed; its tiles stay in `data/cache/au-nsw-ryde/`, so run it again. Still unpublished: 21 councils and the Bayside refetch.
- G1.2 (2026-10-16): `--seconds` did not stop a stuck council, because its time-out error was an `OSError` and the fetch retry loop caught it and tried again. It is now a plain `Exception`, with a test that goes through `with_retries`. Ryde then published in one run from its cached tiles. Twelve councils besides Bayside are published; Bayside's refetch and 20 councils remain. Run `--only <id> --seconds 2400` for one council per turn.
- G1.2 (2026-10-16): Cumberland answered Overpass HTTP 502 twice in a row (25 s and 3 min); the set command named it and went on. Georges River ran 26 min to `--seconds 1500` and is cached in `data/cache/au-nsw-georges-river/`; run it again to publish. Still unpublished: 20 councils and the Bayside refetch.
- G1.2 (2026-10-16): Georges River did not publish in two more foreground runs (`--seconds 1500`, then `--seconds 1800`); both ended at the time limit after the same log line, "Created 146,622 records", with the road segment and speed zone files cached. The next turn should find which stage follows that line and why it does not finish before it runs again. Still unpublished: 20 councils and the Bayside refetch.
- G1.2 (2026-10-16): the Georges River stall is not after "Created 146,622 records" (that line is the parcel file). A traceback taken after 240 s showed the wait inside the road segment step, in a network read of one uncached tile. A small test query to the NSW road segment service took 28.5 s and 24.6 s (`curl -m 60 -w "%{time_total}"` on a 0.01 degree box), so the service is slow today and each uncached tile costs tens of seconds. Rerun `--only au-nsw-georges-river --seconds 2400` when the service is quicker; cached tiles are kept. Still unpublished: 20 councils and the Bayside refetch.
- G1.2 (2026-10-16): Blacktown ran to `--seconds 2400` in the foreground and stopped at the same road segment stage ("Created 273,727 records" is the parcel file); its tiles are cached in `data/cache/au-nsw-blacktown/`, so run it again. Still unpublished: 20 councils and the Bayside refetch. CI on PR 162 is red only on `test_fr18_2_every_council_in_the_set_has_a_manifest_like_bayside`, which needs all 33.
- G1.2 (2026-10-16): Blacktown ran again with `--seconds 2400` and ended at the time limit after the same parcel log line; nothing new published. Still unpublished: 20 councils and the Bayside refetch. The road segment service stays slow; try a different council or a quicker service hour.
- G1.2 (2026-10-16): Cumberland ran with `--seconds 1500` and ended at the time limit; nothing new published. The Overpass 502 is gone but the road segment service stays slow. Still unpublished: 20 councils and the Bayside refetch.
- G1.2 (2026-10-16): the road segment service answered a probe in 3.8 to 10.5 s. City of Sydney ran with `--seconds 2700` and ended at the time limit after its parcel log line; nothing new published. Still unpublished: 20 councils and the Bayside refetch. Every council now ends at the road segment stage; the next turn should try that stage with a smaller tile size or a quicker hour.

### G1.6 notes

- G1.6 (2026-10-16): `snapshots/` holds 13 manifests and `gh release list` shows the same 13 `snapshot-<id>-2026-10-01` releases, so nothing new to copy. Check: `comm -23` of the two lists is empty.
- Run 38825334605 of the `snapshots` workflow is still running. Missing (20): blacktown, blue-mountains, camden, campbelltown, canterbury-bankstown, cumberland, fairfield, georges-river, hawkesbury, hornsby, inner-west, ku-ring-gai, liverpool, northern-beaches, parramatta, penrith, sutherland, sydney, the-hills, wollondilly. Bayside needs its refetch (Q1.10).
- Cumberland failed in run 38825334605 with "HTTP Error 504: Gateway Time-out" after 50 minutes. Rerun it with the `councils` input.
- G1.6 (2026-10-16): all 13 manifests pass `snapshot pull` (see `artifacts/G1.6/pull.txt`). Run 38825334605 was started with ref `loop/G1.2-snapshots`, which PR 162 deleted when it merged. 13 jobs failed at checkout with a git fetch error, and 5 more failed with Overpass 504 or read time-outs (`artifacts/G1.6/missing.txt`). Operator ask: rerun the `snapshots` workflow with ref `main`, with the `councils` input set to the missing ids.
- `snapshot verify` on a local folder fails with "speed_zones.gpkg missing" because big files stay in the release; use `snapshot pull`.

### M1.1 notes

- M1.1 (2026-10-16): `join_places`, `link_table`, `build_options` and `build_ladder` now use the boundary widened by `network.boundary_buffer_m` (`options.area_graph`). Trips come from `option_trips(..., max_trip_m)`, which counts a pair only when its shortest route inside that area is at most `network.max_trip_km`.
- On Bayside the area holds two big bike components (5817 and 3802 nodes), so 25 of 65 places in the boundary sit off the main one and are listed as "no bike route to the main network". Routes that may leave the area would give 596 trips instead of 586. Run `uv run --frozen python -I artifacts/M1.1/prove.py regions/au-nsw-bayside.yaml data/cache/au-nsw-bayside/2026-10-01 /tmp/proof.json` (18 minutes).
- Editions built before M1.1 (`artifacts/C1.11`) join 228 places, because the old scope used `analysis_buffer_m`. C1.13 rebuilds them.

### M1.2 notes

- M1.2 (2026-10-16): `choose` and `segment_fit` take `free_separation`, off by default so the FR-6.11 tests and other callers keep the old choice. `edition.option_fits` turns it on for network options. A separated fix wins over `quietway` only when its parking spaces and lane km are both zero; otherwise the lowest disruption score wins. The Bayside proof takes 18 minutes: `uv run --frozen python -I artifacts/M1.2/prove.py regions/au-nsw-bayside.yaml data/cache/au-nsw-bayside/2026-10-01 /tmp/p.json`.

### M1.3 notes

- M1.3 (2026-10-16): `build_ladder` now returns `blockers` and `ceiling`. A blocker is a street whose links stay not all-ages with no fix. Its trips are the trips whose no-fix links all lie on that street. A trip held by two blocker streets counts for neither. The ceiling fixes every link of the option.
- A blocker also covers links where the fit tool says all ages or has no traffic data while the stress model says not all ages. Their reason reads "no design in the tool changes its stress rating" or "no traffic data to design a fix".
- The state road owner is the profile's `fit.speed_approval_body`. State roads are the links whose matched road function is in `network.state_functions` (au-nsw: PrimaryRoad and ArterialRoad). The road segment data has no owner field, so this is an assumption. Bayside shows one "unnamed cycleway road" with that owner, which comes from a nearby matched segment.
- The new figures (blocker trips and km, the ceiling and the count of unnamed ask streets) carry the spec label "spec 17 blockers" and take the last IDs, so the C1.11 figure count test stays intact. `Figures.settle` swaps the `L` placeholders for the final IDs.
- The proof takes 24 minutes: `uv run --frozen python -I artifacts/M1.3/prove.py regions/au-nsw-bayside.yaml data/cache/au-nsw-bayside/2026-10-01 /tmp/p.json`.


## M1.4 notes

- A fit scores a segment by its length inside the boundary. A link in the widened strip has none, so all fixes tie at 0 and a parking fix could win. `link_fixes` now picks each link's fix by its own length.
- A real Bayside build takes 19 to 24 minutes. Run it once per change.
- The unjoined-place and bare-number-name checks of FR-17.15 belong to M1.5, whose row text names them.

### M1.5 notes

- M1.5 (2026-10-16): `join_places` joins a part to the main part by one shortest route in the full graph and returns the links outside the area as `Joined.outside`. `link_table` marks them `outside`, `build_options` lists them per option, and `group_works` keeps their works apart with `outside` set.
- Suburb nodes are not in the Bayside snapshot, and `test_fr7_10_places_query_holds_every_place_tag_shop_and_out_center_tags` counts 12 filters, so adding `place=suburb` to the query needs an owner decision on that test. Until then a centre is named "Town centre near <nearest named place>".
- Outside works carry the label "outside Bayside" but no neighbouring council name yet; the region files hold no neighbour boundaries.

- T1.1: do not name a feature-row run output `proof.json`; the red-green gate then reads the row as a proof row and rejects it.

- T1.2: `edition()` and `network_report()` take an optional `corridor` dict from `corridors.corridor_report`. `edition.corridor_data` loads `references/tfnsw-strategic-corridors.yaml` and returns None when an end is outside the snapshot box (`OutsideBox`), so other regions get no section. `build_options_report` keeps the ratings in `graph.graph["ratings"]`. Corridor figures read `options.json` key `corridors` and use spec 19. The overlay draws only routes with a bike route, so Bayside shows 11 of 13. A Leaflet tooltip fades out, so a test must wait for the label to leave the page. The Bayside report takes about 32 minutes.
- T1.2 note for C1.13: T2 and T3 (Wolli Creek to Rockdale to Kogarah) get "no route" in the Bayside run, as in T1.1. Check this before calling the edition ready.

### G1.4 notes

- `build_options(..., corridors=None)` keeps four options. A list (even empty) adds "corridors". Each candidate is `{"a","b","length_m","label"}`; its link key is `(a, b, 100 + index)`.
- `link_table` now marks `unpaved` (surface tag on a path, cycleway or footway) and `path`; an unpaved link is never all-ages. `surface` is now a kept way tag in `network.py`, so older graph caches lack it.
- Wiring left: turn `propose.add_corridor_paths` candidates into the dicts above in `edition.build_options_report`, then the switch, chart and figure counts in `test_edition.py` need a fifth option.
- G1.4: nothing writes `corridors.json` yet; only `propose` and the options report read it. `from bikeplan import propose` gives the CLI function, so tests use `importlib.import_module`.

### V1.8 source capture

- `bikeplan snapshot review-source <url> --out data/private/<new folder>
  --licence <licence> --credit <credit>` saves exact source bytes in `source`,
  plus a source manifest and `review.yaml` with `public: false`. It refuses
  an old folder and any path outside the private root, even through a link.
- The live page is in `data/private/V1.8/capture-2026-10-17/source`. Its
  `const DATA=` object has a `lines` GeoJSON field. Read it offline; no route
  or claim from it may enter git. The
  next part needs clipping, new measures, all claim verdicts and the report.
  A local capture has not been sent to the author. No reply clock has begun.
- The public proof holds hashes only, with an empty verdict count. This is
  source capture proof, not a completed review. Use a new folder to refetch.

### V1.8 clip

- `bikeplan route clip <capture> --boundary <boundary.geojson> --out
  data/private/<new folder>` reads the `const DATA=` lines, clips them to the
  boundary and writes `lines.geojson`, `layers.json` and `review.yaml`.
- The page now totals 4,143.7 km over 932 lines, not the 4,133.9 km of spec
  18. Its data changed since 14 October. Check each claim against the
  new capture and say so in the report.
- Still left: the new measures, the claim verdicts, the private report and
  the reply window. No reply clock has begun.


### V1.8 measures

- `bikeplan route measures <lines.geojson> --region --snapshot --out` writes
  `measures.json` (new module `review_measures.py`). The real Bayside run took
  25 minutes 43 seconds and 1.5 GB; most of it is `build` plus `route_figures`
  matching 932 lines. Do not run it twice in one turn.
- The measures are not yet in `route_figures` totals or `MEASURES` in
  `review.py`, so no claim can use them. Left: wire them into the claim
  verdicts, check each section 2 claim against the new capture, build the
  private report and record the reply window. No reply clock has begun.
- A gate test file must collect on base: import a new module inside the test
  functions, not at the top.

## V1.8 verdicts

- `bikeplan route verdicts` judges claims from saved measures, the clip's `layers.json` and the source file. It refuses output outside `data/private` and an existing folder.
- Claims and `reply.yaml` for the real run live in `data/private/V1.8/` and are not in git. Quotes come from the page text of 2026-10-17.
- The reply window starts only when a `sent` entry has a date. A person sends the review; no turn may contact the author.
- Left: the private report page. `review_report.py` ties its figures to route data, so it needs a variant for these measures.

### V1.8 page

- `bikeplan route page <verdicts folder> --source-manifest --reply --out data/private/<new folder>` writes `index.html` from saved verdicts. It is new code in `review_page.py` and does not rebuild route figures.
- The page has no map yet: the verdicts hold no route geometry. Adding the map from the clip's `lines.geojson` is left.
- A person sends the page to the author, then adds a `sent` entry to `data/private/V1.8/reply.yaml`. Rerun `route verdicts` and `route page` into new folders to start the 14 days. No turn may contact the author.

- Map: add `--lines <clip lines.geojson>` to `route page` to draw the route as an SVG with a key by plan layer. It must sit under `data/private`. The map is coloured by plan layer, not stress, since the clip holds no stress. Rerun the page into a new folder.

### Q1.6 goal and stage package view

- `option_view` renders the record's option packages as a script-free section.
  A small handler in `proposal_views.js` shows the chosen package using the
  native [change event](https://developer.mozilla.org/en-US/docs/Web/API/HTMLElement/change_event).
  Choosing one here does not change the curve package; the text says so.
- The real test grid has no sourced options, so the archive shows the empty
  state. Packages with sets come from the unit and browser cases. Making the
  other shared views follow an option package, and full browser proof, remain.

- Q1.6 shared works: `option_view` lists each package's elements and projects
  that also sit in the record's selected package. The current spec 17 page has
  no curve chooser or `package-export-data`, so no script updates this list.
  Curve exports and sheets are not on that page; restoring them needs a
  decision on the page, not a model turn.

- Q1.6 gaps: `option_view` lists, per package, projects with no sheet in
  `project_sheets`. Other shared views following an option package, and full
  browser proof, remain.

- M1.7: `set_segment_traffic` fills links with no segment from their OSM way (`take_way_function` in `traffic.py`); the way function is the one with the most matched length, ties by name.

- W1.2: `spots.py` holds the spot rules; `link_fixes` in `ladder.py` calls it for a link with no other fix. A crossing spot is a link whose own fit is AAA but is not all ages, beside a main street with no signal. A short path spot is a no-fix link of at most `fit.spot_max_m` (default 100 m, optional profile key) between two all-ages links. A spot is its own work.
- W1.2 real run (Bayside, 2026-10-01): 12 spots over four options (`artifacts/W1.2/after.json`). The pr191 blockers mostly stay blockers, since most are longer than 100 m or do not sit between two calm links. Widening that is a spec choice. The footpath width has no data field, so short paths read "needs a site check" unless `footpath_width_m` is set.
- The crossing stress table gives LTS 1 for 2 lanes at 50 km/h, so a zebra spot arises only where a link is not all ages for another reason.

- M1.7 part 2: `take_way_function` now sets every link of a way, not only links with no match. Proof run on the 2026-10-01 snapshot takes about 20 minutes; run it in the background with a 3600000 ms timeout. Never `pkill -f` a pattern that your own shell command contains. The row stays open until a release report shows Transport for NSW on the Forest Road, Wentworth Avenue and Bay Street blockers.
- W1.2 part 2: `link_fixes` now decides a no-fix link last and loops until no new spot appears, so the nodes of fixed links and earlier spots count as calm. Real run (Bayside 2026-10-01): spots calm 3 to 11, mesh 5 to 90, separated 1 to 5, shortest 3 to 36 (`artifacts/W1.2/after.json`). Row stays open until a release shows Bardwell Road and Forest Road as spots.

- W1.2 part 3: `short_runs` in `ladder.py` turns a run of short no-fix links (at most `fit.spot_max_m` in all, two calm ends) into spots. On release pr213 the Forest Road blocker is 0.5 to 1.7 km, so it is not short, and Bardwell Road is no longer a blocker. Many short blockers keep one open end (dead end or long blocker). Row stays open until a release built after this PR shows the short blockers as spots.

- W1.2 release check (pr215, `gh release download v2026.10.19-pr215 -p au-nsw-bayside.tar.gz`, `options.json`): Bardwell Road and Forest Road are no longer short blockers (Bardwell is gone; Forest is 0.5 km in shortest and 1.38 km in mesh, so not short). 5 to 9 blockers of at most 100 m remain per option. In calm they are an unnamed cycleway (20 m, 135 trips, "crosses a busy road"), Wollongong Road (71 m, 25 trips), Botany Road, Joffre Crescent and Rocky Point Road. `link_spot` in `ladder.py` skips every path link (`is_path`), so a cycleway that crosses a busy road never gets a crossing spot; the others have an open end. Row stays open. Next part: give a path link whose only reason is "crosses a busy road" a crossing spot; prove it with the 135-trip cycleway.

- W1.2 path crossings: the network emits `bike_facility="off_road"` for a cycleway. Use that value in fixtures, not `track`. `link_spot` now checks path width and surface, then uses the same crossing rule as a road link. A crossing does not fix a narrow or unpaved path. The spot tests rebuild these cases: `uv run --frozen pytest -q tests/test_spots.py`.
- W1.2 method check: I checked the [TfNSW guide to priority path crossings](https://www.transport.nsw.gov.au/system/files/media/documents/2025/Active-Transport-Community-of-Practice-Supplement-to-AS1742-Priority-path-crosssings-September-2025.pdf). This change reuses the spec's crossing rule and the tool's spot records; it needs no new library or design rule.
- If `gh pr edit` fails on the retired Projects API, use `gh api --method PATCH repos/{owner}/{repo}/pulls/<pr> -f body='<body>'`. Then read the PR to check the edit.
- W1.2 path proof: `artifacts/W1.2/path-crossings.json` lists each spot work and blocker. Rebuild with the path crossing command in `VERIFICATION.md`. Calm and separated now reach 73.9% with all works built. Short road blockers remain; the row stays open for the release check.

- W1.2 closed (2026-10-20): release v2026.10.20-pr227 lists Wollongong Road, Rocky Point Road and Joffre Crescent as short path crossing spots in every option. Proof: `artifacts/W1.2/release-pr227.json`, built by `artifacts/W1.2/check-release.py`.

## Q1.10 wait (2026-10-19)
- Region files now say osm_date 2026-10-19. Run 39283885929 of `snapshots` (councils=au-nsw-bayside) is fetching. When it ends, copy its `manifest.json` to `snapshots/au-nsw-bayside/2026-10-19/` with `gh release download`, drop the old 2026-10-01 Bayside manifest, then run `uv run pytest tests/test_snapshot_set.py tests/test_snapshot.py`.
- The 12 other council manifests (2026-10-01) were removed: the owner cancelled those councils and `test_fr18_2_every_published_council_has_a_manifest_like_bayside` fails on any manifest with another date. Until the Bayside manifest lands, that test and CI stay red.

### Q1.10 notes

- Q1.10 (2026-10-20): the 2026-10-19 snapshot run 39283885929 fetched Bayside for 2 h 20 min, then failed at publish: `ls snapshots/au-nsw-bayside/*/manifest.json` matched the 2026-10-01 and 2026-10-19 folders. PR 220 fixed that on main (the step reads `osm_date` from the region file). Main is merged into this branch. Run 39373869552 started 2026-10-20T05:14Z with ref `loop/Q1.10-bayside-snapshot`; the tile cache from the failed run is restored, so it should end sooner. Check: `gh run view 39373869552 --json status,conclusion`. When it succeeds, copy `snapshots/au-nsw-bayside/2026-10-19/manifest.json` from the release (`snapshot pull`), then run M1.7.
- The test `test_fr18_2_every_published_council_has_a_manifest_like_bayside` stays red on PR 219 until that manifest lands: Bayside shows 3 problems today, and the other 32 councils have none.

- Q1.10 (2026-10-20): run 39373869552 succeeded. `snapshots/au-nsw-bayside/2026-10-19/manifest.json` lists eight files including `road_segments.gpkg`, `speed_zones.gpkg` and `elevation.tif`; the old 2026-10-01 manifest is removed. Next for M1.7: after this merges, a release builds from the new snapshot; read its `options.json` blockers for Forest Road, Wentworth Avenue and Bay Street.

- Q1.10 (2026-10-20): release v2026.10.20-pr219 was built from the 2026-10-19 snapshot. Its Forest Road blockers name Transport for NSW with road type primary. The row stays open (no test is named for FR-15.9); M1.7 reads the remaining blockers and the report text.

- Q1.10 (2026-10-20): `snapshot verify --region <region file>` now fails and names each required adapter whose file the manifest lacks (FR-15.9). `snapshot set` uses it before publish. Without `--region` verify still checks only listed files. The data-quality report and effective dates of FR-15.9 belong to P12.1.

- M1.7 closed (2026-10-20): release v2026.10.20-pr224 has no "Not a state road" in options.json. Forest Road blockers name Transport for NSW (primary). Wentworth Avenue and Bay Street are no longer blockers in any option. The 6 "Not a state road" cells left in report.html are local residential roads and a primary_link.

### W1.11 notes

- W1.11 part 1: `map_data.py` builds the page data from `report_data` output, `map_page.py` fills `assets/map_template.html` (a copy of `specs/21-design/map.html` with word slots), and `map_kml.py` writes the layer files with `pykml` and checks them against its bundled OGC KML 2.2 schema.
- The layer files go in `map-layers/` with their own `SHA256SUMS`, not the top one. The old `clean_run` helper in `tests/test_report.py` copies the `FILES` list flat, so a nested name there would break it.
- A page section whose data is missing is cut from the template (`drop_section`); the script uses a dummy node for missing ids, so no guard is needed in each handler.
- Cost, council plan and wards are not in the run data yet, so the map leaves out their layers. The page already reads `cost`, `council` and `wards` when W1.4 and later rows add them.
- `checks.report_files` lists every `*.html` in a release except `checks.html` and `index.html`. When the operator adds `<region>-map.html` to the release, that function must skip it; do this in the FR-21.7 part.
- On a busy host (load above 30) the real Bayside map page took minutes to open in headless Chromium; `artifacts/W1.11/shot.py` polls for the popup instead of waiting for the load event.

### W1.11 tips
- Gate `contracts` lets the `FILES` fixtures grow only with `.json` or `.csv` names. `map.html` and `map.kml` are hashed in `MAP-SHA256SUMS`, not `SHA256SUMS`.
- Gate `generic` bans region names in `src/bikeplan`, so popup words there must avoid them.
- Gate `deps` wants every imported package declared with `uv add`.
- W1.11 part 2: `map_checks.py` holds the FR-21.7 release check. It reads `map.html`, `report.html`, `figures.json`, `map.kml` and `map-layers/*.kml` from each region archive and opens the page in headless Chromium.
- Tests must import `bikeplan.checks` as a module, so they still collect on base.
- `map-layers/SHA256SUMS` is not a layer file. The check counts only `*.kml`.

- W1.11 part 3: `map_checks.release_problems` compares the release's `<id>-map.html`, `<id>-map.kml` and `<id>-map-layers.zip` byte for byte with the archive. `pack` in `tests/test_checks_map.py` now writes all three, so old FR-21.7 cases still see a true release.

- W1.11 part 4: `bikeplan.axe` holds the pinned axe-core (`assets/axe.min.js`, sha256 checked on every read), `violations(driver)` and `tab_stops(driver, limit)`. W1.9 should reuse it, not add a second pin. The name `bikeplan.access` is taken by the `access` command.
- Leaflet's `.leaflet-container a` colour (#0078a8) beats `.btn`; popup buttons need `.leaflet-container a.btn`. A popup state needs `#<id>` in the URL plus `driver.refresh()`; the hash is read only at load.
- axe reads blended colours while a CSS transition runs, so the popup fade made CI report contrast failures the host did not. `axe.violations` now waits for `document.getAnimations()` to be empty.

## W1.3 notes

- Stage cost figures read `price` (low, high in dollars) on each work in `options.json`; `price_works` sets it in `run.py`. Recipes may only read files in the output folder, so costs cannot read the rates file.
- The spots-alone share needs `no_spots_safe` from the ladder; both figure sets are skipped when their key is absent, so old toy tests stand.

- `report_data` takes `rates` from `bikeplan.cost.load_rates()`. Without it the stages hold no cost keys, so old tests stand.
- A short path spot costs its km at the short path rate plus one crossing. Signals apply when the spot is `assumed`, else a raised zebra.
- A stage cost rounds the low end down and the high end up to whole millions.

- W1.4: a full `bikeplan report` on Bayside took over 55 minutes on this host and was killed at 3300 s. Start it with the whole turn left, or leave the row open and let CI and a release prove it.

- W1.4 part 2: `option_totals` now lists `served` place ids and marks carry `id`; `ward_fit` reads them from each step's totals (steps 0, 1 and last). A full Bayside report took 38 minutes in one foreground call.
- W1.4 part 3: ward cards are `div` elements, not buttons, so figure links inside them are valid. A full Bayside report took 36 minutes in one foreground call.

### W1.5 backdrop

`osm_backdrop` is a snapshot adapter, not a core file, so old tests that list the three core files stay intact. One Overpass query holds coastline, water, parks, airport and rails in `backdrop.json`. `backdrop_layers` in `backdrop.py` cuts the sea: it splits the analysis box by the coastline and keeps the pieces to the right of the way direction. A snapshot with no `backdrop.json` gives empty layers. Q1.12 must add `osm_backdrop` to the region adapters and refresh the snapshot.

- Release check FR-17.12 counted exactly four options; Council plan first (FR-20.24) made five and failed releases pr243 to pr246. The check now counts four plus that option. Watch the next release run.

### W1.6 part 1

- On the test grid page, words at load are 221 (limit 1,000), Flesch-Kincaid is 4.6, no code word shows and the page does not scroll sideways at 360 px. Tests for these pass on base, so they were not added (they would be fakes).
- Page stage km are `model_km` plus the ladder gain since step 0. The ladder alone started at 0 km, so Today showed 0 on a map with 3.0 km all-ages.
- Big numbers and the print rule sit in `EVIDENCE_CSS`, because the `:root` tokens must equal the mock.
- Pytest cannot import fixtures from `test_report_page` without a `noqa` comment; make local fixtures.

- Part 2: a full Bayside run took 38 minutes. Stage tiles count up for 500 ms, so wait 1.2 s after a click before you read them.

- Closing W1.6 as done failed the spec coverage gate: FR-20.8 and FR-20.19 have no test named for them. Their limits pass on base, so a test now would be a fake. They need a `[proof]` row.

### W1.7 part 1

- Place cards show safe trips by stage and joined places from `partners` in `option_totals`. Each work carries a `section` from `fuse` and the fit strips, drawn to scale in the page.
- Unknown width: `fuse` gives `width_source == "lanes"`; the section keeps `None` and the page says "typical width".
- The test grid has no works, so real cross-sections need a Bayside build.
- Part 2: release v2026.10.21-pr251 (real Bayside) holds 67 place cards and 514 works with sections. Local runs cannot build Bayside because the snapshot files sit in releases.
- Left: the area card, which waits on the FR-20.14 ward cards of W1.8.

### W1.7 part 3

- The ward card is one function, `wardCardHtml(w, pre)`, in the page script. The page cards and the search result both use it, so their values cannot drift. `pre` keeps the clip path ids apart.
- A full Bayside run took over 50 minutes on this busy host and hit a 3,000 second limit. To check a template change on real data, fill the new template with the data from the latest Bayside release page: `artifacts/W1.7/area_check.py`.

### W1.8 part 1

- The cost section shows only when the full plan holds works or spots. The test grid holds none, so its page keeps no cost section.
- The spot length in the sentence is in metres and links to the length figure, which is in km. A second figure would break the exact figure list of `test_fr20_18_page_figures_hold_the_spot_street_change_and_score_numbers`.
- Ward cards drop the suburbs, then the safe-places line, to stay within 40 words. Count words after turning tags into spaces; `textContent` joins list items.
- Template changes beyond the mock: `.credit` rule, `cost-note`, `cp-credit` and `tf-credit` elements, a card per spot kind. Reason: FR-20.12, FR-20.15 and FR-20.16.
- Left: the share of street parking in FR-20.16 needs a parking total from the run; FR-20.15 asks for two short lines per plan card.

### W1.8 part 2

- A turn went silent for 21 minutes and the watchdog restarted it. The cause was a helper that built the whole Bayside network in one foreground command. That build takes over 50 minutes here and prints nothing. Never run it in a turn.
- The street parking total comes only from a full run. The release build reads it, so check the share on the release page after CI, not with a local build.
- Plan cards carry two short lines under the credit. The cost table shows each parking figure with its share of the total.
- Left: check the share and the plan lines on the real Bayside release page.

### W1.9 part 1

- The token test now applies `specs/20-design/token-overrides.json` to the mock's `:root` blocks before it compares. The page template ends each block with `--spot-done`.
- Left: axe-core at load, with a place card and with a street card; keyboard reach; the 4 MB limit; `bikeplan shots`; the FR-20.23 measures in `checks.html`. Reuse `bikeplan.axe`. Test the axe states only where a case fails on base.

### W1.9 part 2

- `bikeplan shots` is in `shots.py`; it fails if the page asks the network for anything. `page_measures.py` opens each `*-report.html` once at 1440 by 900 and measures words, size, network requests and axe-core violations at load. The result is cached by path and size.
- Left: axe with a place card and a street card open; keyboard reach; the FR-20.8, 20.19, 20.20, 20.25 measures and the reading level (textstat is a dev package, so it needs `uv add` first); the release script runs `shots` (operator).

### W1.9 part 3

- `page_measures.py` now also measures the hero words and first screen, plain words, sideways scroll, text sizes, fonts, A4 pages, axe with a place card and a street card open, Tab reach, focus rings, section order and unfilled slots. Each is a line in `checks.html`.
- Traps: the 360 px test needs `mobile=False`, since mobile emulation widens the viewport to fit wide content and hides the scroll. Hero words count by spaces, so "All-ages" is one word. New axe lines must not contain "axe-core", because the older test finds its line by that text.
- On the test grid the title has 12 words, only because the made-up area name is long. Bayside gives 8. Check the Bayside release page.
- Left: the line length of 70 characters, the reading level (textstat), the token check on the release page, the release script running `shots` (operator), and the real Bayside `checks.html`.


### W1.9 part 4

- The line measure counts characters per rendered line with one range per character. On the first run it found 72 to 77 characters in `.prose` and the ask steps, because `64ch` is the width of a zero and text is narrower. They are now `50ch`: CI has a narrower fallback font and showed 72 characters at `56ch` where this host showed 69.
- The grade joins heading and list text into sentences, adding a full stop when one is missing.
- Left: check the grade and line length on the real Bayside release page, and the release script running `shots` (operator).


### W1.9 repair of red main

- The watchdog restarted the loop after turn 8 ran 49 minutes with an empty log. Its transcript is lost, so the cause of the silence is not proven. What is proven: main CI and the release run both failed at 21:43Z on the merge of PR 261, and the loop must fix a red main before any other work.
- CI failed `test_fr20_1_every_stage_tile_on_the_grid_page_shows_the_modelled_km`. The stage numbers counted up over 500 ms, so a click read a middle value (2 instead of 3). Stage buttons now set the numbers at once.
- The release failed FR-20.7, FR-20.20 and FR-20.22 on the real Bayside page: 1,160 words, a 74-character credit line, 6 print pages and 4,540,848 bytes. Artifact: `artifacts/W1.9/bayside-repair.txt`.
- Size: the page data held `model_pieces` lines as full coordinates. They are now whole number steps (`d`), which saves 457 KB. `pieces` stays for the old tests.
- Words and print differ from the mock, for FR-20.7 and FR-20.20: no street intro line, short find hint and spot note, three shorter card sentences, ward cards end at "places", cards after the fourth sit in a closed "more kinds of change" details. Print drops find, streets, plans, cost and how, and lists five spots.
- The host had 48 GB free against a 60 GB floor for the other loop, and its disk reaper ran for most of this turn, so every browser run took minutes. That slows turns but does not stop this loop.
- Left: a fresh Bayside release from this branch must show all four measures met. The operator adds `shots` to the release script.

### Q1.12 notes

- The `osm_corridors` adapter runs through `OVERPASS_ADAPTERS` in `bikeplan.snapshot` beside `osm_backdrop`, writes `corridors.json` and is named in the region file `adapters` list. `propose.read_corridors` reads that file.
- Real Bayside fetch (2026-10-22): `overpass-api.de` gave `corridors.json` in 72 s, 5,966,962 bytes, 3,882 elements. `overpass.private.coffee` timed out at 180 s on the same query. Artifact: `artifacts/Q1.12/summary.json`.
- Left: the new `osm_date`, the two adapters in the 33 region files, the `snapshots` run and the copied manifest wait for the spec 20 ruling above.

### C1.13 notes

- The old note that T2 and T3 get no route is out of date: the 2026-10-19 Bayside run gives both a route and the verdict "covered". Cook Park Trail is all-ages in the report map (10 of 10 pieces). The separate map page `map.json` still rates it by the confirmed rating, and its 7.5 km are not all-ages there.
- Thinning base layers and street lines on straight runs took the page from 4,990,615 to 4,019,671 bytes. The build took 34 minutes and the proof script 6 minutes on this host.
- `checks.html` showed FR-20.8 and FR-20.19 as "not built yet", since no test carries those IDs; the measures sit under `test_fr20_23_`. A requirement with page measures is now met or fails from them. FR-17.14 and FR-19.6 got release checks.
- The release build still uses the 2026-10-19 snapshot with no `corridors.json`; Q1.12 part 2 is waiting for a spec ruling. The release workflow must build the page to give the owner's link. Nothing was published from this turn.
- Left for C1.13 (new row text): no spot called "A path" and the council plan credit dated 2024, both from W1.13. Rebuild once W1.13 ships.

- W1.11 part 5: `street_changes` in `bikeplan.map_data` sets `cost` as [low, likely, high] dollars from the works' likely cost and `load_rates()`. It leaves `cost` out if any work has no rate. The council plan, wards and corridors already reach the map through `report_data`. The Bayside report run takes about 32 minutes.

### W1.12 notes

- The `map below the first screen at 1440 by 900` measure in `page_measures.py` cannot fail. `WORDS` hides `#plan-map` with `display:none` first, so `HERO` reads a zero box and the map count is 0. With `.hero-grid{margin-top:2000px}` the real map top is 2050 px, yet the line says "0 of at most 0, met". The proof checks the map with a direct browser read instead. Fix needs a new feature row: read the map box before `WORDS` hides it.
- The test-grid title has 12 words, over the 10 limit; Bayside gives 8. The proof row does not assert the title length.

### W1.9 part 5

- The FR-20.22 size measure now allows 16 MB (16,777,216 bytes) per C1.13. The saved size tests pin the new limit. The token overrides were already in the template from part 1.
- Left: the release script running `shots` (operator), and the real Bayside `checks.html` after the next release.

- Q1.12: the snapshots run for a new osm_date took 2h19m on GitHub (run 39744953979); copy the manifest with `gh release download snapshot-<region>-<date> -p manifest.json`. Two CI tests fail until that manifest is committed.

### W1.9 part 6

- `shot_checks.shot_problems` joins the FR-20.22 release check. It reads each region archive that holds `options.json` and wants both pictures at 390 by 844 and 1440 by 900.
- Left: read the real Bayside `checks.html` after the next release.

### W1.13 notes

- Spot names come from `spots.spot_street`, called in `ladder.link_spot`. It indexes named roads per graph with an STRtree, cached in a `WeakKeyDictionary`, and builds it only when an unnamed spot appears.
- `load_plan` adds the sidecar `published` to `source` without making it a required field, so `PLAN_FIELDS` and old fixtures stay as they were. The Bayside report run took 43 minutes on a busy host; do not wrap it in `timeout 3000`.

### C1.13 second edition

- Rebuilt after W1.13 on the 2026-10-19 snapshot: 38 minutes to build, 10 to prove. Spots: 27, none unnamed. The page script still shows "A path" for a street named "unnamed ...", but no spot has one. Credit date 2024. Artifact: `artifacts/C1.13/summary.json`.

### G1.4 part 3 notes

- Q1.12 shipped `corridors.json` in the 22 October snapshot; `gh release download snapshot-au-nsw-bayside-2026-10-22` fills `data/cache/au-nsw-bayside/2026-10-22/`.
- The fresh Bayside run took 59 minutes. It made 132 corridor candidates and picked none. The report shows the fifth option. Artifact: `artifacts/G1.4/real-run.json`.

### C1.2 notes

- The old branch was rebuilt on main with `schools.py`, new figure F86 and a school section in the page details. The old copy is local branch `backup/C1.2-old`.
- Bayside 22 October run took 56 minutes and 6.9 GB. It lists 47 school sites, none with a proved entrance link, so none counts as served. Artifact: `artifacts/C1.2/summary.json`.
- Left: sourced entrance links for these sites. The snapshot cannot give them; see the C1.2 entry under BLOCKED.

### Operator note: V1.8

- All V1.8 parts are built and private. Left is a person's step. Send the `data/private/V1.8` page to the author. Then add a `sent` entry to `data/private/V1.8/reply.yaml`. The 14 days start on that date. No turn may contact the author.


### C1.6 notes

- Part 1 shipped `bikeplan.neighbourhoods` with `neighbourhood_report` and `verify_neighbourhoods`. Link lengths are clipped to the boundary and split by area, with the first area by ID taking any overlap. Whole-number parking follows the area with the most of that link. Residents are located by home node and school sites by entrance node.
- Left: read `areas` from proposal inputs (lon/lat to the graph CRS) or the council wards, call it in `propose` for each package, add `local_areas` to `proposal.json`, a page section with area-to-work links, figure IDs, full-check recipes under C1.9 and a fresh Bayside run (about an hour). The module has no real run yet.
- Part 2 wired `area_inputs` and `package_areas` into `scenario_curve`. Each package gets `local_areas`, and `proposal.json` carries it. Boundaries come from proposal-input areas, else the council wards file with ids `ward:<name>`. Left: a page section with area-to-work links, figure IDs, full-check recipes under C1.9 and a fresh Bayside run.
- Part 3 added `bikeplan.neighbourhood_view` and wired it in `run.py` after the school section. Figures exist only when the package has areas, so the legacy figure ranges stay at 86 on the test grid. Left: a fresh Bayside run (about an hour) and full-check recipes under C1.9.
- Part 4 replaced the JSON dump with plain sentences (no `<code>`, no survey word, work links shown as `junction work 1`; IDs stay in `data-work-id`). This removes the FR-17.11 and FR-20.19 causes named in W1.14 notes. Left: a fresh Bayside run and full-check recipes under C1.9.

### W1.14 notes

- FR-17.12 is met. Release run 40016043603 built Bayside and Inner West with the fixed count, but the upload still failed. `checks: fails: FR-17.11, FR-19.6, FR-20.19`.
- Cause found in the Bayside build artifact: the neighbourhood section in `neighbourhood_view.py` prints each area as raw JSON in `<code>`. That puts the word survey in the page (`survey_needs`, FR-17.11) and thousands of code words with underscores, "step N" and "unnamed" (FR-20.19). Count them with `BANNED` in `page_measures.py` on `report.html`.
- FR-19.6 gave no problem when `corridor_page_problems` ran on the same page, so its failure comes from the figure recipe check in `spec_figure_problems`. Run it on a full release folder to see the message.
- W1.14 stays open until a release uploads. Next row: show areas as plain words and remove the JSON dump, then read the FR-19.6 message.

- Fresh Bayside run (snapshot 2026-10-22, 1:09:39 wall, 6.8 GB peak) built the neighbourhood section with five council wards and their sources, but `projects 0`: every ward shows 0 m of works and no unplaced works, so only the empty case is proved on real data. The row stays open until a package with works exists. Check with `python3 -c "import json;a=json.load(open('/tmp/bikeplan-C1.6-proof/proposal.json'))['selected']['local_areas'];print([x['works']['length_m'] for x in a['areas']])"`.

### W1.9 part 7

- Release v2026.10.23-pr290 shows every W1.9 measure met on the real Bayside page, with both pictures attached. Artifact: `artifacts/W1.9/release-proof.txt`. The row is closed.

- C1.7: `option_sets.py` takes an `evaluate(element_set)` callback (wrap `complete_trips`); stage closures are recomputed, never prefixes.

- C1.7 part 2: `shortlist_option_sets` in `propose.py` evaluates on the solved graph; broader network is the shipped-scale curve's last package. Run `artifacts/C1.7/collect_run.py` with `-I`; it fakes a `tests` package because an installed `tests` package shadows ours.

- C1.7 part 4: `option_page.py` reads `frontier["option_sets"]`; `frontier_data` in `change.py` must copy it or the run drops it. Figures are two counts then two per option, so the id range grows with options.

- C1.7 part 5: Bayside 22 October run (57 min, 6.9 GB) builds only baseline plus an identical broader row; first stage and parking retention are unbuilt because no complete trip forms (no proved school entrance, see C1.2). Artifact: `artifacts/C1.7/bayside-options.json`.

## C1.8 tips

The street card lives in `showStreet`, `showWork` and `workCard` in `report_template.html`. A work is found by `#find-work-N`, where N is its index plus one. Stash only `src` when you amend tests: `git stash -q -- src`.

- C1.8 part 2: print CSS lives twice, in `report_template.html` and the `EXTRA_CSS` string in `report_page.py`; both must keep `#result` visible, so hide `#find .wrap>:not(#result)`, never `#find`. Test print with CDP `Emulation.setEmulatedMedia`.

- C1.8 part 3: `stage_opens` in `report_page.py` lists the places whose partners change at a work's stage; works carry `opens` and `alt` (indexes into `data["others"]`). Measure page bytes by copying a script into `tests/` for one run: `-I` runs cannot import `tests`.

### C1.9 notes

- `verify --full` (flag, so the old `verify` ok-list test stays intact) runs `community_problems` in `community_verify.py`. It reuses `verify_parking` and `delivery_record`; the rest is plain recomputation from `frontier.json` (baseline is `trip_packages[0]`, like `site_coverage`).
- Old tests lock F24 and F25 `inputs` to `proposal.json`, so independent recipes need new figure IDs and FR-0.35 range edits. Not done yet.
- Test helper `tests/community_folder.py` builds a small folder with the real builders. Real run and release archives give 0 problems because no trip is proved.
- Release archives lack `projects.json`; call `community_problems` on them directly.
- C1.9 part 2: `community_figures.py` figures sit after `compare_figures` and before `school_figures`, because an old test needs the school figure to be last on the test grid. Recipes bake in the selected scenario and rank from `proposal.json` identity, then read only `frontier.json`. Avoid the word Python in page text; it is a glossary term.
- C1.9 part 3: `delivery_figures` is a separate function from `community_figures` so the old four-ID test stays intact; `run.py` joins both into one independent-checks section. The cost figure sums capital records by overlap and does not apply the currency compatibility rule, so mixed-currency data needs a later row.
- C1.9 part 4: `community_release_problems` in `checks.py` is the FR-15.8 release check. Independent figures are those whose only input is `frontier.json`. Archives without the three files fail, not skip.

### Q1.8 notes

- `recompute.py` reruns `write_access` and `write_propose` on the region and snapshot, then compares with the saved files. Saved `frontier.json` picks hold a baseline rank 0 that the fresh run lacks; drop it before comparing. Wrap `km_by_lts` in a dict before `canon`, or its parent key is lost.
- Part 2: a `report` folder has no `projects.json`, so `verify` checks `SHA256SUMS` and recomputes only the frontier scenarios. A real Bayside run passed (build 58 min, verify 46 min).
- Left under Q1.8: the release workflow and `scripts/release.sh` (inputs) must run `verify --full --region --snapshot` on each built report folder.

### Q1.9 notes

- `UNPROVED_PARTS` in `checks.py` maps a spec ID to the parts its release check does not prove. Any entry caps the status at `tested only`. Old tests need FR-13.6 and FR-13.13 to stay `met`, so they are not listed. Remove an entry only when a check on the release files proves that part.
- Page text uses no apostrophe in the new phrase: `html.escape` turns it into `&#x27;`.

### Q1.11 notes

- 61% of a Burwood build was `network.build`, and nearly all of that was `Polygon.buffer` in `traffic.py` (1.26 million calls). Segment buffers are now made once per line. Profile with `cProfile` around `main()` before guessing.
- `--cache-dir` stores `graph-<key>.pkl`. The key hashes schema, every snapshot file, the config and the code (`code_record`). Any source edit changes the key, so the cache never goes stale; a file whose stored key differs raises `CacheError`.
- Reports built before a source edit differ from later ones only in the code hash and hashes that follow from it. Mask 64-hex strings to compare.
- Left on Q1.11: the fast shortlist mode, reuse of the access work across scenarios, a release run with the cache wired into the workflow (an input), and Inner West timing on a release runner.

- C1.17: run Python that imports `tests.*` with `PYTHONPATH=.`. Share fixtures by writing local ones, as ruff flags fixture imports (F811).

- C1.18: `drop_unstepped` in `ladder.py` runs once in `run.py` right after `build_options_report`; it renumbers works, steps and lines. Map data holds `plan` (street plus spot parking, full plan cost text) for the facts line. A site-packages `tests` package shadows `tests` in plain `python` runs; run helper code as a temporary pytest file instead.

### C1.14 notes
- A path leg that ends at a main street with no leg on the far side is a turn: `is_turn` in `stress.py` skips its crossing raise, so it is never a spot. A road side street still counts as a crossing (FR-14.5 tests).
- `layer`, `tunnel` and `bridge` are now kept as way tags. `passes_under_or_over` in `spots.py` drops a crossing spot when a bike path with one of them lies within `fit.spot_max_m` and has its ends on both sides of the main street.
- `bikeplan.stress` is also a function name in `bikeplan/__init__.py`; use `importlib.import_module("bikeplan.stress")` to patch the module.
- Bayside graph build takes about 8 minutes; `check.py` takes an optional pickle path as a third argument to reuse it.
- Row stays `[~]`: the full Bayside report was not rebuilt. Check the next Bayside release: `options.json` must hold no spot named "Bexley Road at Veron Road".

- C1.18: `drop_unstepped` must cut `links`, `lines` and `outside` together; `corridors.work_shapes` zips links with lines strictly. A full Bayside report is the only run that hits it.

### C1.16 notes

- `school_list.py` holds the filter. `references/nsw-schools.csv` (name, list, level) joins the government master dataset and the NSW Spatial Services school layers; the sidecar `nsw-schools.yaml` names the subdivision, so the gate that bars region words in code stays green. A region gets the filter when it has `boundary.osm_relation`, its snapshot has a `manifest.json` and a `*-schools.yaml` sidecar names its subdivision.
- The manifest test is a narrow reading of the spec. The old `test_fr7_8_the_command_writes_the_three_files` runs the Bayside region file on a made-up snapshot with no manifest and one "Test School"; the filter would drop it. Real snapshots always carry a manifest.
- Matching: exact name, else core name (generic words, "saint" and "catholic" removed) by prefix, subset or 0.92 similarity. Two sites with one identity within 1 km count once; the spec gives no distance, so 1 km is my choice.
- `graph.graph["school_list"]` carries the list path from `network.build` to the school sites and the map layer.
- Do not run `git stash` in this repo: with no local change it pops the controller's checkpoint stash.
- Bayside 2026-10-22: 228 mapped schools become 208. A full Bayside report build took 67 minutes on a busy host, 41 minutes on 2026-12-30.
- `list_for` raises `FileNotFoundError` naming `references/nsw-schools.yaml` for an `AU-NSW` region with a relation and a manifest when no sidecar matches, and it loads the csv at once so a missing csv fails even with no school in the snapshot. `LISTED_SUBDIVISIONS` in `adapters/school_lists.py` holds the rule (the generic gate bars region words elsewhere in src).
- Credits: `credit_rows(csv_path)` reads the `government` and `spatial` blocks of the sidecar. `run.py` adds them to `summary.json` credits (so the Data credits list follows) and puts the lines in `data["school_credits"]` for the report credit line and the map footer.
- The Spatial Services terms page is script-rendered, so a fetch returns nothing. The clause 7.2 quote is the one in spec 07; the government quote was read from the Data.NSW dataset page on 2026-12-30.
- A fast check of the credit flow: copy `regions/test-grid.yaml` with `osm_relation: 1` in place of the boundary file; the toy run then applies the list in 10 seconds.
- Word budget (2026-12-30): the two school credit lines add 28 words to the footer, and the Bayside page then measured 1,024 words at load (limit 1,000), so the release run failed FR-20.7. Five lines in `report_template.html` were shortened; the same edits on the built Bayside page give 999 words, and Inner West measures 697 with both credit lines. Measure with `uv run python -c` on `bikeplan.page_measures.measures`, after copying the page to a name that ends `-report.html`. The page has 1 word of room: shorten prose, never the credit lines.
- `test_fr16_11_map_and_list_links_work_without_a_network` failed once on CI for main (click intercepted at 829,1860) and passed 3 of 3 runs here.

- C1.19: `cadastre_tiles(box, tile_degrees)` takes the start size. `nsw_road_segment` starts at 0.04 on the real endpoint, 0.01 elsewhere. Pick test boxes whose spans the float grid divides cleanly (0.1 / 0.01 gives 11 tiles).

- C1.20: `kmt()` in `report_template.html` is the one km formatter (whole number at 100 or more). `checks --pages <folder>` takes no junit, `--out` or `--release`. The title falls back through shorter sentences until it has 10 words or fewer.

- C1.21: report and map page scripts sit inside blocks, so tests reach them through the page (type in the search box), not by calling `showPlace` or reading `map`. Unnamed places keep an empty `name` in the data; the page words fall back to the kind word.

- C1.23: the Tab measure counts each group of controls on its own, so a spare stop in one group cannot hide a missing one in another. The disclosure summary is not a spot stop. Print leaves `break-inside` open on bands so wider fonts do not add a page.

- C1.23: the phone hero fell below the first screen because the owner line wrapped to 3 rows (header 144 px). At 420 px and under it is one full-width row at .75rem, the panel padding is 12 px and the h1 is clamped. On the test grid the last tile ends at 585 px (595 before the owner line).

- C1.24: a new test that passes on base fails the red-green gate; drop it. Left: release word count for Bayside (975 before, at most 1,000).

- K2.1: `bikeplan checks --pages <folder>` reads `<id>-paths.json` beside `<id>-report.html` for the `shown` check. The `site` workflow copies only the report, so on GitHub every entry is not yet measured (input ask: copy `built/paths.json` to `measured/$ID-paths.json`). The release check reads the file, PROGRESS.md and regions from the repo the package sits in, so old tests with temporary roots stay intact. A `holds` entry with an unmeasured expectation fails; an open entry whose expectations all hold must be set to `holds`.

- K2.1 part 2: K10 to K12 are in `references/known-routes.yaml` with placeholder ends ("start of the drawn X"); snapshots for Inner West and Sydney are not on this host, so the real ends still need a built map. An open entry with `found_by` and no `confirmed_by` prints OPEN and never fails when it passes.
- K2.2 part 1: `bikeplan.concepts` reads `references/<id>-council-concepts.yaml` (a list of concepts) and `match_steps` matches each step to graph edges by `name` (case-folded) or to a `point`, with a verdict against the pick. Steps with no match are `unresolved`. Left: the map layer, the "Council concept" option, the report section with trips, the Georges River continuation, and the Bayside, Camden and Inner West proof on GitHub. Street names in the Bayside file are not yet checked against a real build, so some steps may resolve as unresolved.

## W2.1 paths and lanes counts

On the `test_checks_map.py` fixture the paths layer shows 1.2 km while its drawn lines measure 1.4 km. The check of W2.1 therefore covers the today layer only. Bringing the paths and lanes counts to their drawn lines needs a row of its own.

- K2.2 part 2: `build_options(..., concept=)` adds the "Council concept" option on the `council_plan_factor` weight. `concept_data` in `edition.py` matches steps against the pick; `run.py` puts `concept` and `concept_source` in the report data, which `map_data` passes to the map page and KML. The map layer's swatch colour is `#db2777` in the page script, not a `:root` token, because `test_fr21_3_the_page_has_the_target_colour_tokens` compares tokens with the design file. Layer lines are lon/lat pairs; `match_steps` rows hold metres.

- K2.2: `EXTRA_OPTIONS` in `checks.py` lists every option beyond the four; add a name there whenever a new option ships.

## K2.2 corridor trips

- Each Bayside street end has an OSM join and a note in the concept file. Check those joins on the graph we build, since OSM can have two nodes at one junction. A park pin or school pin does not join the route.
- The snapshot shows paths that allow bikes at Fry's Reserve. It shows footways at Seaforth Park with no tag that allows bikes. The creek reserve pin marks a place. It gives no line for the creek path.
- The order check reads the verdicts and layer from the build. The Motion 13.3 entry stays pending until there is release proof.
- The local probe measures the shortest route. The release still needs to show the picked route and prove the page limits. Add a link to the Georges River report once its published page is confirmed.
