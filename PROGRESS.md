# Progress

The loop works these rows from the top down, one row per turn. A row is done (`[x]`) only when its PR merged to `main` with green CI.

Marks: `[ ]` open, `[~]` started, `[x]` done. 🔒 waits on a sign-off. 👤 needs a person. Each row ends with the spec IDs its tests must cover.

## Launch blockers: work these first, top down

The owner launches the public site when these rows are done and every council in `site-reports` is rebuilt.

- [x] **C1.19** [reasoning] The road segment fetch starts from bigger tiles: NSW Road Segment takes 40 to 53 s a request whatever the box size (30 December 2026: 0.01 degree 47 s and 53 s, 0.04 degree 44 s, 0.08 degree 40 s), so the 0.01 degree grid keeps Hawkesbury (5,698 tiles), Wollondilly (5,664) and Blue Mountains (3,304) from finishing. The real service starts from tiles of 0.04 degrees and splits a full one (2,000 segments) into quarters as now. `cadastre_tiles` takes the start size as an optional argument, and `nsw_road_segment` takes an optional `tile_degrees`; with none given, the real endpoint starts at 0.04 and any other endpoint at 0.01, so the existing tests, which count requests on a 0.01 grid and check that `ADAPTERS` holds `nsw_road_segment` itself, do not change. Cadastre and speed zone tiling stay as they are. The stored segments, the full-tile rule, the service error, the tile cache and the stop-and-resume behaviour stay as they are, and the request rate does not rise: one request at a time (FR-10.3, FR-18.2)
- [x] **C1.20** [reasoning] Every council report meets the page rules: a length of 100 km or more prints with no decimal in every sentence of the page, including the bike-path note (`D.path_km.all` and `D.path_km.pick`) that shows 259.4 km for Camden and 361.8 km for Blacktown, so no number shows more than three significant figures; a title stays within 10 words for a long council name such as City of Sydney, whose title has 11 today; and `bikeplan checks` gains `--pages <folder>`, which needs no test file, measures every `*-report.html` in the folder against FR-20.7, FR-20.8, FR-20.19, FR-20.20, FR-20.21, FR-20.22 and FR-20.25, prints each measured line, and exits 1 naming the rule and the number when one fails, or when the folder holds no report. Numbers are rounded for display only; recipes and figures keep their values (FR-20.8, FR-20.19, FR-20.23)
- [x] **C1.21** [routine] No search example, search result, card heading or map popup is empty: each example chip takes the first entry of its kind that has a name, a kind with no named entry has no chip, and a place with no name is not listed in the search. Where an unnamed place still shows, in the "Joined by" list of a place card or in a map popup or marker title, it takes the plain word for its kind, such as "Station". Unnamed stations stay in the data, so counts, figures and hashes do not change. `bikeplan checks --pages` prints the axe rule id, impact and selector of each serious or critical violation (from `violations()` in `src/bikeplan/axe.py`, which returns `id`, `impact` and `nodes`) on stderr after the failing line, so a blocked council names its fault in the log; the existing output lines stay as they are. The Hills report fails today with a critical `button-name` violation at `#chips > button:nth-child(2)`, an empty "Try an example" button (FR-20.10, FR-20.21, FR-20.23)
- [x] **C1.22** [routine] A map popup is complete and visible the moment it opens: the C1.21 test `test_fr21_4_an_unnamed_place_on_the_map_takes_the_word_for_its_kind` failed twice in CI with `[''] == ['Station']`. Proved cause: the popup holds its text from the first frame (its `h3` `textContent` is "Station") but Leaflet fades it in from opacity 0 over 0.2 s, and Selenium returns '' for text that is not yet visible. With the fade delayed in a throwaway copy the same read gave `''` while `textContent` stayed "Station". The map sets `fadeAnimation:false`, so a popup opens at full opacity at once, which also suits `prefers-reduced-motion`; no popup text, link or data changes, and the old test stays as it is (FR-21.4)
- [x] **C1.17** [routine] The map page and the glossary promise no safety: the wording of FR-21.9 on every map and report, and a search example from the council itself (FR-21.9)
- [x] **C1.18** [reasoning] The report and the map state one full plan: only works and spots that belong to a step, with spot parking in the map line, and equal parking and cost on both (FR-21.10, FR-20.3). Part 1 shipped in PR 323. Left: the Bayside release of 28 December 2026 failed (run 52402932841), because dropping a work with no step shortens the option's lines but not its links, and outside holds indexes into links. Keep links, lines and outside matched, and prove it with a full Bayside report run that exits 0
- [x] **C1.14** [reasoning] A turn from a path onto a road is not a crossing, and a mapped path under or over a road is used: Bexley Road at Veron Road is no longer a signals spot; check Bestic Street, Cooks River Avenue, Hercules Street and New South Head Road the same way (FR-20.2).
- [x] **C1.16** [reasoning] Only real schools count as schools: check mapped schools against the NSW government and non-government school lists, drop preschools, university buildings and unnamed grounds, count one school once, and rebuild every report (FR-7.1, spec 07 section 3) (every council was rebuilt on 22 October 2026 data on main 029b925: 31 by `site` runs 52942136797 and 52959428793, Bayside and Inner West by release run 52933765374; a run for a real NSW council fails and names the file when `references/nsw-schools.yaml` or `references/nsw-schools.csv` is missing, where `list_for` returns None today and the filter turns off silently; the sidecar states each licence with its basis: Spatial Services names CC BY 4.0 on clause 7.2 of the portal's Terms of Service, credit © State of New South Wales (DCS Spatial Services), saying plainly that the layer states no licence version, and the government list CC BY 4.0 only with the exact quote and URL that support it; every public report that uses the list shows both credit lines where it credits its other sources)
- [ ] **C1.23** [reasoning] Each council report says whose it is, what its school count means and how to correct it. (1) Near the top of the report and of the map page: "One resident’s plan, not a council plan", with a link to the home page and one to "Tell me what is wrong". Both links use full public addresses, so they work on the published site and when the file is opened from a release: the home page is `https://rahulgurjar1983.github.io/bikepathadvocacy/`, and the correction link opens the repo's new-issue page with the council prefilled, as `site/home.html` does; no email, phone or form is published. The site copies reports byte for byte, so nothing depends on where the file sits. (2) Where the school count first appears (the hero tile) and in the stage table, and in every sentence meant to be copied that states a school count (the asks): a route reaches the school's place on the map, and school gates are not checked, with a link to the coverage section (`#school-sites`, opened if it sits in a closed part). The sentence states the facts of that run, such as "I have confirmed 0 of 41 school entrances", and gives the true number when a council has confirmed entrances. (3) Beside the hero cost, that costs use 2025 Victorian rates (the words of FR-20.4, from the rates file). (4) `og:` and `twitter:` tags on the report and the map page: type, title, description, url, image `https://rahulgurjar1983.github.io/bikepathadvocacy/share.png` and its alt text, as `site/home.html` has them. The first screen rule (FR-20.8) and the A4 print rule hold. Bayside is at 999 of 1,000 words (FR-20.7), so trim other text first and lose no fact; Bayside must measure 980 words or fewer. Proof on this machine is the test grid only; no full council report is built here. The real-run proof is the GitHub release build of Bayside and Inner West after the merge, whose pages are measured with `bikeplan checks --pages` and read for each new phrase (FR-17.1, FR-16.4, FR-20.3, FR-20.4, FR-20.7, FR-20.8, FR-20.22, FR-21.3)

## Review repairs: work these before the remaining phases

Tags: [reasoning] needs deep checks, with no larger model by default; [routine] is a scoped build; [proof] only adds tests and proof, with no tool change. A row's spec lists its acceptance cases. Each review row reads spec 15 and the older specs named by its IDs. Rows citing FR-16 also read spec 16; its community framing is the approved report policy.

- [x] **Q1.1** [reasoning] Finite stop rule, exact gain data, correct explanation and curve-limit notice; rebuild Bayside with shipped weights (FR-15.1, FR-8.14)
- [x] **Q1.2** [routine] Enforce private route paths and release exclusion; the input branch adds the ignore rule now (FR-15.18, FR-14.12)
- [x] **Q1.3** [reasoning] Keep reserve, carriageway and usable verge apart; remove circular fit proof; split model margin from source confidence; allow an empty confirmed shortlist with explicit survey options when no eligible project gains enough (FR-15.4)
- [x] **Q1.4** [reasoning] Crossing movements and confirmed, assumed or unknown safety; no absolute child-safety claims (FR-15.5)
- [x] **Q1.5** [reasoning] Count unique people and type gains separately in every output, including route reviews (FR-15.6)
- [x] **N1.5** [reasoning] Map overlays: switchable street calmness today for every street, by level and all-ages only, and schools, stations and town centres, under the option links; prove on the Bayside release in headless Chromium (FR-17.13)
- [x] **N1.1** [reasoning] Network options: join each school, station and town centre to the network; build the four connected options with networkx Steiner trees and the greedy triangulation; deterministic, with "same as" (FR-17.1, FR-17.2, FR-17.3)
- [x] **N1.2** [reasoning] Modelled all-ages rating per option link with the assumed share, and the safety score, safe trips, km by level and places served (FR-17.4, FR-17.5)
- [x] **N1.3** [reasoning] Least disruptive all-ages fix per link, works by street, links with no fix, and each option's ladder with running safety and disruption totals (FR-17.6, FR-17.7)
- [x] **N1.4** [reasoning] Redo the report in the spec 17 order: options side by side, my pick and ask, map with option switch and disruption slider, chart and table, works by street; move old parts to the archive; remove every survey view (FR-17.8, FR-17.9, FR-17.10, FR-17.11). Part 1 shipped `bikeplan.network_report`; C1.11 wired it into `bikeplan report`, moved the old parts to the archive figures and removed every survey view (checks FR-17.11 and FR-17.12 met on the release).
- [x] **Q1.7** [routine] Community outcome and trade-offs first, with costs, stage, gaps and council ask; reorder sections, fold tables and test selection, phone, keyboard and print views (FR-15.3, FR-16.2)
- [x] **C1.11** [reasoning] First councillor edition: the Bayside report from the shipped settings shows the four network options, my pick, its recommended step and its works, with every opening number "met" in `checks.html` from a check on this release's own outputs and no survey content (FR-17.12, FR-17.11, FR-13.14). Part 1 shipped: `bikeplan report` builds the spec 17 page, the opening numbers are figures F32 up with recipes over `options.json`, and `checks.html` runs output checks for FR-17.12 and FR-17.11. This also finishes the wiring that N1.4 left open. Open: a release run on main that builds Bayside and shows both as met, and the owner's links.
- [x] **P11.2** [reasoning] NSW road segment function and lanes set ADT (FR-10.3). Part 1 shipped: the `nsw_road_segment` adapter, the `road_functions` map in the au-nsw profile and the edge matching in `bikeplan.traffic`, proved on one real Bayside tile. Part 2 shipped: the Bayside region file lists the adapter. Part 3 shipped: the per-tile cache. Part 4 shipped: the whole box is fetched and 133280 of 189386 Bayside edges take the function's ADT.
- [x] **P11.3** [reasoning] TfNSW speed zones (FR-10.4, FR-10.9). The `tfnsw_speed_zones` adapter keeps permanent zones, the Bayside region lists it and 35640 of 189386 edges take the zone speed.
- [x] **G1.1** [reasoning] `bikeplan region new` (P10.4 rules) and the Greater Sydney set: 33 region files with Bayside settings except id, name and boundary (FR-18.1, FR-1.11). Shipped: the command with `--pick`, `--id` and `--like`, the set file and 33 region files. Legal default speeds stay with P10.4.
- [x] **G1.2** [reasoning] One resumable command fetches, checks and publishes the snapshot of every council in the set with the Bayside date and adapters, skipping those already published. Ship it now with the councils published so far once CI is green. Stop fetching in turns: the operator's `snapshots` workflow fetches the rest on GitHub runners. The check that all 33 are published moves to the G1.5 proof, and Bayside's refetch moves to Q1.10 under a new snapshot ID (FR-18.2)
- [x] **M1.1** [reasoning] Places only inside the boundary, option links inside the boundary widened by `network.boundary_buffer_m`, and trips only up to `network.max_trip_km` (FR-17.1)
- [x] **M1.2** [reasoning] Fix choice for network options: separated first only when it takes no parking and no lane, otherwise the least disruption score (FR-17.6)
- [x] **M1.3** [reasoning] What blocks trips: blockers by street with trips stopped, reasons, state road owner and the ceiling score; a short ask of at most 10 named streets; the half-unsafe sentence (FR-17.14, FR-17.8)
- [x] **M1.4** [reasoning] Output checks in `checks.html` on the release's own files: places and links inside, ask streets, trip length, parking only where needed (FR-17.15)
- [x] **M1.6** [reasoning] Places and corridor ends snap to the nearest node in the largest connected bike-legal part, within `network.snap_max_m`. On pr191, T2 and T3 (Wolli Creek, Rockdale, Kogarah) had "no route" and Matraville Public School, Bayside High School and Arncliffe Public School were unjoined; check each again (FR-17.1, FR-19.2)
- [x] **W1.1** [reasoning] One rating everywhere: the map, the place counts and every all-ages figure use the modelled rating; F2 stays in the evidence with its own label; a path or cycleway never gets a car-road reason (FR-20.1) Part shipped: path reasons; the map overlay and its km use modelled fields; F2 is labelled confirmed. Part 2: the page reads `model_pieces` only. The check of the page tiles and stage km against `model_km` moved to W1.6. Ruling (spec 20 FR-20.1): keep the confirmed FR-15.5 fields and tests as they are; add modelled fields for the page.
- [x] **Q1.10** [reasoning] Fresh Bayside snapshot with the files of all five adapters, so releases read road segments, speed zones and elevation. Since P11 every release has used snapshot 2026-10-01, whose manifest holds only five OSM files, so release links have no road function, class-default traffic and speed, and no state road owner (AGENT_NOTES M1.7). Set a new `snapshot.osm_date` in every region file (FR-18.1 keeps them alike), start the `snapshots` workflow with `gh workflow run snapshots.yml -f ref=<branch> -f councils=au-nsw-bayside`, and copy its manifest. If the fetch outlasts the turn, record waiting and copy the manifest next turn. The old snapshot test reads the ID from the region file. Then M1.7 checks its blockers on the new release (FR-15.9, FR-18.2, FR-10.3)
- [x] **M1.7** [reasoning] Every link takes its OSM way's road function, for ADT and owner, even when its own line matches another segment. Part 1 (PR 198) filled links that match no segment. On release pr198 the blockers on Forest Road (41 trips), Wentworth Avenue (25) and Bay Street (12) still say "Not a state road"; the release report must name Transport for NSW for each (FR-17.14, FR-10.3)
- [x] **W1.2** [reasoning] Spots: raised zebra crossing, bike and walk signals, and short path and crossing for crossings and short pieces of busy road; rule 172 parking; state road owner; spots join the ladder (FR-20.2). Part 1 (PR 199) shipped the fixes. Left: a spot's neighbours count when a work fixes them (spec 20 Spot term). On release pr199 my pick has 4 spots, scores 16.3% with every work built and keeps 22 blockers, Bardwell Road (45 m, 72 trips) and Forest Road (41 trips) among them; the release must show each short blocker as a spot and the new score. Part 3 (chains of short pieces) shipped. Part 4 (path crossings) shipped; release pr221 confirms it. Ruling of 20 October (spec 20 rulings, W1.2): ends are judged along each trip's path, and a trip's own start or end is a calm end; check Wollongong Road, Rocky Point Road and Joffre Crescent on the next release. Part 5 (open ends judged per trip) shipped. Release pr227 confirms Wollongong Road, Rocky Point Road and Joffre Crescent are spots.
- [x] **W1.0** [reasoning] The owner ruled that each release's report follow the design mock. Make `specs/20-design/mock.html` the report page now, filled from this run's data as `specs/20-design/DATA.md` says: hero, map, search, street changes, the blockers as spots, the TfNSW fit, the ask and "How I know", with every old part inside the closed "Check every number". Leave out a part whose data the run lacks; later W rows add them (FR-20.25, FR-20.18, FR-20.7) Ruling of 19 October (spec 20 rulings, W1.0): dates pass the old digit test; the key spot is an unnumbered dot; numbers link to their figure entries. Spot, street-change and TfNSW numbers now link to their figure entries (local Bayside run: F155 to F164); release pr230 holds F155 to F164 with the right values (27 spots, 29.9, 92.1). Part 4 (spot score, labels, trips and "1 trip") is coded with tests; check it on the next release. Release pr228 fixed the three spot faults from pr209 and pr215: the score without spots reads 29.9, the 27 spots read as 21 short path and 6 signal spots, trips run from 192 down to 0, and a count of one reads "1 trip" (FR-20.13). Release pr230 holds F155 to F164 with the right values. The figure entries for the council numbers moved to W1.4.
- [x] **W1.10** [reasoning] Bike paths today: read the bike paths and painted lanes from the snapshot, group and name them, give their km and the km on my pick as figures, and draw the paths on the report map with their own key entry and card. Release pr229 draws 11.2 of Bayside's 53.7 km of bike paths, 0.07 of the 10.6 km along the bay from Kyeemagh to Captain Cook Bridge, and 0.45 of the 2.75 km beside Muddy Creek; the owner ruled on 20 October that the maps must show them (FR-21.1, FR-21.2)
- [x] **W1.11** [reasoning] The map page: `map.html` and the layer files `map-layers/*.kml` and `map.kml` in each report folder, built from the run as the design target `specs/21-design/` shows, with Google Maps links on every street change, path, spot and place, and their checks in `checks.html`. The owner ruled on 20 October that every release must ship it; the operator adds the release copies once this row ships (FR-21.3, FR-21.4, FR-21.5, FR-21.7, FR-21.8) Part 1 shipped: `map.html`, `map-layers/*.kml` and `map.kml` are built in each report folder (FR-21.3, FR-21.4, FR-21.5), with the street change popups, the Google links and the KML checked against the OGC schema. Part 2 shipped: the FR-21.7 measures in `checks.html`, and the release file list skips `*-map.html`. Part 3 shipped: FR-21.7 fails a release that lacks `<id>-map.html`, `<id>-map.kml` or `<id>-map-layers.zip` or holds a copy that differs from its archive. Part 4 shipped: FR-21.8 axe-core 4.14.0 (pinned by sha256 in `bikeplan.axe`) finds no serious or critical violation on the map page in the four states, and the keyboard reaches every control with a focus ring. Part 5 shipped: each street change holds its low, likely and high cost in the page and in its layer file; the council plan, wards and corridors were already in the map. Left: only full acceptance on a Bayside release completes the row. The release script now attaches `<id>-map.html`, `<id>-map.kml` and `<id>-map-layers.zip` when the report folder holds `MAP-SHA256SUMS` (FR-21.6). The FR-21.7 checks must fail a release that lacks any of the three. Accepted on release v2026.10.22-pr268: it holds all three map files with matching SHA256SUMS, Cook Park Trail at 18.285 km, M6 Shared Path at 5.889 km and 329 priced street changes.
- [x] **W1.3** [reasoning] Stages and cost: Today, First stage and Full plan values for my pick; costs from `references/cost-rates.yaml` as rounded ranges, "cost not known" and "at least" (FR-20.3, FR-20.4) Part 1 shipped: `bikeplan.cost` and the stage data (`cost`, `cost_low`, `cost_high`, `cost_text`, `cost_missing`, `n_works`, `n_spots`, work `cost`, `spot_cost`, `cost_note`) for Today, First stage and Full plan. Part 2 shipped: figures for the share of trips made safe by spots alone and for the low and high stage costs.
- [x] **W1.4** [reasoning] Areas and council plan: ward values from `references/au-nsw-bayside-wards.geojson` (suburbs with none), the council plan verdicts from `references/au-nsw-bayside-council-plan.geojson`, both found by region ID, and the "Council plan first" option (FR-20.5, FR-20.6, FR-20.24). Each council number on the page links to its own figure entry, as W1.0 did for the spot numbers Part 1 shipped: ward values, council plan verdicts and the Council plan first option are coded with tests, found by region ID, with a figure entry for each council number (FR-20.5, FR-20.6, FR-20.24). Part 2 shipped: per-ward places with a safe trip today, at the first stage and in the full plan, each with a figure (45 on the local Bayside run, 38 minutes). Part 3 shipped: ward-card numbers link to their figure entries (35 on the local Bayside run). Part 4 shipped: council plan placemarks in the KML layer files hold their plan verdict. The Bayside release pr248 passed the release check (five options, 24 council verdicts, no failed check).
- [x] **W1.5** [reasoning] Map backdrop: the snapshot fetches sea (cut from the OSM coastline), water, parks, railways and the airport; the map draws them with every street as a thin grey line (FR-20.9)
- [x] **W1.6** [reasoning] The five-minute page: hero, map with stage buttons and Play, part order, at most 1,000 words and Flesch-Kincaid 8.0 at load, plain words, look, and every old part inside the closed "Check every number" (FR-20.7, FR-20.9, FR-20.18, FR-20.20); match the design target in `specs/20-design/`. Every all-ages tile and stage km on the page equals the run's modelled `model_km`, never the confirmed F2 km (FR-20.1) Part 1 shipped: stage km start from the run's `model_km` and add each stage's gain; hero numbers are at least 40 px at 390 px; the A4 print hides five parts and fits 4 pages. Part 2 shipped: a full Bayside run measured 959 words, grade 6.4, no banned word, no sideways scroll at 360 px, and tiles of 106, 157 and 161 km. The hero-screen and plain-word limits moved to the proof row W1.12 (spec 20 rulings, W1.6).
- [x] **W1.12** [proof] [reasoning] Proof of the hero and plain words on the test-grid page: at 390 by 844 and at 1440 by 900 the title, sentence and four numbers lie in the first screen, and at 1440 by 900 the map does too; a planted code word, "step 4", "unnamed" or a four-figure decimal in the visible text fails the check. Both limits already hold on base (W1.6 part 1), so these cases are proof-only (FR-20.8, FR-20.19)
- [x] **W1.7** [reasoning] Find your place: offline search, place cards, street cards with to-scale before and after cross-sections, `#find=` links (FR-20.10, FR-20.11). Part 1 shipped: place cards with trips by stage, street cards with to-scale cross-sections, `#find-` and `#find=` links. Part 2 shipped: the real Bayside page holds 67 place cards and 514 works with a cross-section. Part 3 shipped: choosing an area opens the same ward card as the page, with its map, values and figure links.
- [x] **W1.8** [reasoning] The story parts: fix cards, the spots, ward cards, the plans we have, cost and change side by side, and the ask (FR-20.12, FR-20.13, FR-20.14, FR-20.15, FR-20.16, FR-20.17)
- [x] **W1.14** [routine] Every release since pr273 fails: `bikeplan checks` reports FR-17.12 "au-nsw-bayside: 6 options, not four", so nothing is uploaded (runs 39929275484 to 39986232698). The 2026-10-22 snapshot brought `corridors.json`, so the report now holds Corridors first (FR-18.6) beside Council plan first (FR-20.24). Make the FR-17.12 check count the four FR-17 options plus each of those two that the run built, and fail on any other count. The row closes when a Bayside release from main uploads with FR-17.12 met (FR-17.12, FR-18.6, FR-19.6, FR-20.19). Operator check of 24 October on the builds of run 40016043603, with the checks on main: every release check is met on Bayside; two fail on Inner West only. FR-19.6: "au-nsw-inner-west: no TfNSW corridors section on the page", because the corridor file holds Bayside's 13 segments only; apply the FR-19.6 check only to a region whose run lists corridor segments, as FR-19.6 now says. FR-20.19: the Inner West opening prints "83% of 4043 short trips"; print every count of 1,000 or more with a comma wherever the page or map page shows it (Bayside's counts were under 1,000, so its page passed).
- [x] **W1.9** [reasoning] Access and proof: pinned axe-core with no serious or critical violation, keyboard reach, 16 MB (raised from 4 MB by the owner on 22 October; spec 20 rulings, C1.13), the `bikeplan shots` command (the operator added it to the release on 22 October: the build job writes `shots/` and `SHOTS-SHA256SUMS`, and the release attaches `<id>-phone.png` and `<id>-desktop.png`; `checks.html` must fail a release that lacks them, as FR-21.7 does for the map files), and the FR-20.23 measures in `checks.html` (FR-20.21, FR-20.22, FR-20.23). On release pr209, axe-core finds a serious contrast failure: white numbers on the orange spot markers reach 3.58:1. Apply `specs/20-design/token-overrides.json` (spot #c2410c at 5.18:1, finished spots #1d4ed8) to the page template, and make the FR-20.25 token test compare the page with the mock after those overrides
- [x] **Q1.12** [reasoning] Second Bayside snapshot refresh once W1.5 and G1.4 ship: add the corridor file of FR-18.6 and the backdrop layers of FR-20.9 under a new `osm_date`, as Q1.10 did (FR-18.2, FR-20.9, FR-18.6). Part 1 shipped: the `osm_corridors` adapter fetches `corridors.json` (72 s, 6 MB on Bayside). Left: the new `osm_date`, `osm_backdrop` and `osm_corridors` in the adapters of the region files, the `snapshots` run and the copied manifest. The ruling of 22 October (spec 20 rulings, Q1.12) lets the two saved tests follow the new date; go ahead with the refresh.
- [x] **W1.13** [reasoning] Spot names and source dates. On release pr263, 5 of the top 10 spots read "A path", because their own piece has no name; name them by the busy road they cross and the nearest local street, as FR-20.13 now says (on pr263 these give "Bexley Road at Veron Road", "Bestic Street", "Queen Victoria Street at Wolseley Street" and "Botany Road at Tunbridge Street"). The council plan credit reads "2026-10-17", the day the operator read it; show the sidecar's `published` date, "2024" (FR-20.13, FR-20.15)
- [x] **C1.13** [reasoning] Second councillor edition: the Bayside five-minute report from the fresh snapshot and shipped settings, with every opening figure, every FR-17.15 check, the TfNSW section and every FR-20.23 measure "met" in `checks.html`. Before calling it ready, check that no spot is called "A path", that the council plan credit shows 2024, and that T2 and T3 (Wolli Creek, Rockdale, Kogarah) have a route and that Cook Park Trail is all-ages on the map (FR-17.12, FR-17.15, FR-17.14, FR-19.6, FR-20.23) The page may grow to 16 MB (FR-20.22, ruling of 22 October): set `MAX_PAGE_BYTES` to 16 MB and keep every part, layer and map detail; thin lines only where no point moves more than 1 m.
- [x] **M1.5** [reasoning] Join the parts of the network that meet only outside the area by the shortest outside route, labelled "outside Bayside" and never in the ask; unjoined only when the full graph cannot reach; no bus-only stations, merged duplicate places, named town centres (FR-17.1, FR-17.15). Part 1 shipped: parts that meet only outside the area join by the shortest outside route, drawn, labelled and kept out of the ask; bus-only stations and same-name neighbours are dropped; centres take a suburb or nearby place name; `checks.html` tests bare-number names and unjoined places. Part 2 shipped: the places query asks for suburb and locality nodes. The neighbouring council name is retired by the spec 20 ruling; the fresh Bayside proof is C1.13.
- [x] **T1.1** [reasoning] TfNSW corridors file from spec 19, indicative routes, the part inside Bayside, cover verdicts and works on corridors (FR-19.1, FR-19.2, FR-19.3, FR-19.4)
- [x] **T1.2** [reasoning] Report section, opening sentence, table, credit and the "TfNSW corridors (indicative)" overlay (FR-19.5)
- [x] **G1.4** [reasoning] Fifth network option for Bayside, Corridors first, with paved-only all-ages corridor links and new path works (FR-18.6, FR-14.11). Part 1 shipped: `build_options` takes corridor candidates and adds the fifth option; unpaved path links are not all-ages and get a new path work; candidates become new path works at the path cost. Part 2 shipped: the report reads `corridors.json` from the snapshot, lists the FR-14.11 candidates and adds the fifth option with its new path works. Part 3 shipped: the 22 October snapshot holds `corridors.json` and the fresh Bayside run shows the fifth option in the report, switch and chart. Its 132 candidates are not picked.
- [~] **V1.8** [reasoning] Review the Active Transport Superhighway from its public CC BY 4.0 GeoJSON inside Bayside: every claim of spec 18 section 2 gets a verdict with figures; keep it private until the author has had two weeks to reply (FR-18.7, FR-14.7, FR-14.8, FR-14.12). Part 1: private source capture with URL, licence, credit, date and hash. Part 2: clip the GeoJSON to Bayside (done, private). Part 3: new measures (done, private). Part 4: claim verdicts and reply window record (done, private). Part 5: private report page (done, private). Part 6: route map on the page (done, private). Left: send the review to the author (a person does this) and wait the two weeks.
- [x] **Q1.6** [reasoning] Closed by the spec 20 ruling: one record, my pick at its stage, drives the page, and the curve chooser and option-following views are retired. Mark the AGENT_NOTES spec issue resolved by that ruling, ship PR 192 and close the row (FR-15.2, FR-16.1)

## Community proposal: before the remaining phases

The approved order is proposal and trade-offs, network map, options, neighbourhood impacts, street plans, delivery, then evidence. Read spec 16. The example 40 schools, 500 parking spaces and 20 roads is not a target or a real result. Missing field data must stay visible; it does not block honest report features. PR 111 shipped width rules only. A concept, confirmed shortlist and focused survey plan are distinct outputs. Do not turn all missing fields into the next council ask.

- [x] **C1.1** [reasoning] Prove complete directed trips to known entrances; show joined routes, separate groups, gaps and strict versus first-leg claims (FR-16.3)
- [~] **C1.2** 👤 [reasoning] Unique school-site coverage before, after and newly served; named entrances, source coverage and per-site resident reach, with no invented pupil count (FR-16.4)
- [x] **C1.3** [reasoning] Unique residents gaining useful complete trips; keep scope, first-leg assumptions, population proxies and missing groups explicit (FR-16.5, FR-15.6)
- [x] **C1.4** [reasoning] Actual route types, unique roads and works sections, named endpoints and precise before/after lane, parking and access changes (FR-16.6)
- [x] **C1.5** [reasoning] Parking before, removed, added, after and net by street; expose local losses, special uses and incomplete inventory (FR-16.7)
- [x] **Q2.4** [reasoning] Optional sourced proposal inputs, owners, approvals, cost bands, stage and next ask; hash and validate metadata, unknown is never zero or funded (FR-15.14, FR-16.10)
- [~] **C1.6** [reasoning] Neighbourhood benefits beside impacts; source boundaries, allocate physical works once, union residents and expose unallocated records (FR-16.8)
- [x] **C1.7** [reasoning] Baseline, useful first stage, parking-retention option and broader network; test goals, non-prefix stages, dependencies and actual trade-offs (FR-16.9). Parts 1 to 3 shipped: `option_sets.py`, `frontier.json` `option_sets` built from `solve` picks, goals from proposal inputs, and budget and impact-bound goals. Part 4 shipped: report section and figures. Part 5: Bayside run done; no complete trip forms until C1.2 entrance links exist, so every kind shows its reason
- [x] **C1.8** [routine] Offline street search, map/list links and local plans with before/after works, impacts, alternatives, gaps and next decision; phone and print proof (FR-16.11, FR-15.3). Parts 1 to 3 shipped: search by work ID, package and stage label, map and list links, unmeasured building effects, survey gaps, cost, next decision, end points, lasting against temporary changes, mitigation gap and print of the card, route completed, destinations and alternatives. The byte measure on the real release pages shipped.
- [~] **C1.9** [reasoning] Independent headline recipes and full checks of routes, school sets, resident unions, local works, parking, stages and costs; tampering still fails after rehash (FR-16.12, FR-15.7, FR-15.8). Part 1 shipped: `community_verify.py` and `bikeplan verify --full`. Part 2 shipped: `community_figures.py` adds four figures (trips, residents, roads, parking) with recipes that read only `frontier.json`. Part 3 shipped: `delivery_figures` adds school, stage and cost figures with `frontier.json` recipes. Part 4 shipped: `checks.html` FR-15.8 runs the full community check and figure recipes per archive. Left: proof on a run with proved trips.
- [~] **Q1.8** [reasoning] Recompute fixes, safety, margins, access and stop from inputs; reject tampered but rehashed outputs (FR-15.7). Part 1 shipped: `recompute.py` and `bikeplan verify --full --region --snapshot` recompute scores, fixes, flags, margins, safety lengths, picks and stop. Part 2 shipped: report folders recompute, and a real Bayside run passed. Left: the release workflow and `scripts/release.sh` calling it (inputs).
- [~] **Q1.9** [reasoning] Public checks prove every part of each claim; plain Python recipes derive answers from raw data (FR-15.8). Part 1 shipped: `UNPROVED_PARTS` in `checks.py` keeps a requirement at `tested only` while a part lacks release-output proof (FR-13.10 byte rebuild, FR-15.8 stop recompute). Left: `scripts/release.sh` and the release workflow run `verify --full --region --snapshot` (inputs, see Q1.8); then empty the FR-15.8 entry
- [ ] **C1.10** [reasoning] Fresh Bayside community report in the approved order, honest unknowns, selected-package agreement, browser/print proof, all recipes, full checks and a green public release (FR-16.13)
- [ ] **C1.15** [reasoning] Every change in the report shows its share of what is there today: parking, traffic lanes, lower speed limits, and cost against a year of council, council roads and state spending; the site then reads these totals from the report (FR-20.16)

## Later data and run work

- [~] **Q1.11** [reasoning] Reuse immutable graph and access work with versioned cache keys; cold and warm output bytes match; fast and full modes have labels (FR-15.16). Build times on release runners: Bayside 1,833 s (run 40016043603) then 2,329 s (run 40031384232); Inner West 3,527 s and 9.6 GB peak, then past the limit. Bring each council build under 45 minutes.

## Phase S: Scaffold (operator)

- [x] **S0.10** Operator: isolate bounded model workers, reap child builds, retain full-run hash checks and clarify unshipped feature tests and useful default concepts (FR-0.37, FR-0.35, FR-0.2)

- [x] **S0.9** Operator: own PR scheduling, stable controller, visible bounded waits, additive report contracts and private release path checks (FR-0.34, FR-0.35, FR-0.36, FR-0.31)

- [x] **S0.8** Operator: save unfinished loop work before main sync and restore the same branch without lost files or index state (FR-0.33)

- [x] **S0.7** Operator: wait for the first plan reset and skip old releases with no index; keep API failures strict (FR-0.13, FR-0.31)

- [x] **S0.1** Gates: red-green, test retention, no comments, no source reads, reading level, secrets, spec coverage, verification, inputs, generic code, ledger (FR-0.2, FR-0.3, FR-0.4, FR-0.5, FR-0.6, FR-0.7, FR-0.8, FR-0.9, FR-0.10, FR-0.16, FR-0.17, FR-0.18)
- [x] **S0.2** Ralph loop, row picker, lean agent turns, cost log, model escalation, quiet CI wait and PR shipping (FR-0.13, FR-0.14, FR-0.20, FR-0.21, FR-0.22, FR-0.23, FR-0.25)
- [x] **S0.3** Git hooks and Telegram notes (FR-0.15, FR-0.19)
- [x] **S0.6** Operator: use the $20 plans well; medium Sonnet/Sol first, bounded high-effort retries, larger models only by opt-in (FR-0.32)
- [x] **S0.5** Operator inputs: proof gate, task model routing, bounded stalls, attempt logs and safe release tags (FR-0.27, FR-0.28, FR-0.29, FR-0.30, FR-0.31)
- [x] **S0.4** 👤 Operator: prove the loop end to end on a real turn: it picks P0.1, opens a PR, CI passes and the PR merges itself (FR-0.13, FR-0.22, FR-0.23, FR-0.25)

## Phase 0: Foundation

- [x] **P0.1** CLI: `bikeplan --version`, `--help` and the subcommand frame (FR-11.1, FR-11.9)
- [x] **P0.2** Docker image pinned by digest and `scripts/smoke.sh`; the operator then adds the CI `smoke` job (FR-11.2, NFR-8)

## Phase 1: Config and profiles

- [x] **P1.1** Region file loader with checks and the config hash (FR-1.1, FR-1.6, FR-1.8, FR-11.4)
- [x] **P1.2** Standards profiles `au-nsw` and `generic` with sources and road class defaults (FR-1.2, FR-1.3, FR-1.4, FR-1.5, FR-4.9)
- [x] **P1.3** Region files for Bayside, Cambridge and the test grid, and `bikeplan config show` (FR-1.7, FR-1.9)

## Phase 2: Snapshot

- [x] **P2.1** Overpass client: pinned date, retries, User-Agent and manifest entries (FR-2.2, FR-2.4, FR-2.10, NFR-4)
- [x] **P2.2** Boundary from a relation, and the network and places queries (FR-2.3, FR-7.10)
- [x] **P2.3** `bikeplan snapshot fetch` writes every file and the manifest (FR-2.1)
- [x] **P2.4** Kontur population adapter (FR-2.8)
- [x] **P2.5** `bikeplan snapshot verify`, `publish` and `pull` (FR-2.5, FR-2.6, FR-2.7)
- [x] **P2.6** Bayside snapshot for 2026-10-01 published, then pulled and verified on a fresh clone (FR-2.9)

## Phase 3: Network

- [x] **P3.1** Graph from OSM XML in metres, with bike access and one-way rules (FR-3.1, FR-3.2, FR-3.3)
- [x] **P3.2** Speed and lane parsing with profile defaults (FR-3.4, FR-3.5, FR-3.10)
- [x] **P3.3** Bike facility, parking and width tags (FR-3.6, FR-3.7, FR-3.8)
- [x] **P3.4** Stable segment IDs, signal points and `bikeplan network summary` on Bayside (FR-3.9, FR-3.11, FR-3.12)

## Phase 4: Stress

- [x] **P4.1** Furth mixed traffic table with km/h speed bands (FR-4.1)
- [x] **P4.2** Furth painted lane tables (FR-4.2)
- [x] **P4.3** Paths, protected lanes and the AAA rule (FR-4.3, FR-4.6)
- [x] **P4.4** Signals, refuges and Mineta crossing stress (FR-4.4, FR-4.5)
- [x] **P4.5** Reasons and `bikeplan stress`; Bayside stress summary as the artifact (FR-4.7, FR-4.8, NFR-5)
- [x] **P4.6** Summaries count each segment once inside the boundary; rerun the Bayside network and stress summaries. The P3.4 summary shows 2621 bike km and the P4.5 summary 4875 km for the same snapshot (FR-3.13)
- [x] **P4.7** Paths and footways that bikes may use follow FR-4.6 and FR-4.10, not the street rule. On the Bayside snapshot, 7248 path and footway edges at level 1 fail with `not AAA: no motor traffic data`, which is 19.3 km of path (FR-4.6, FR-4.10)

## Phase 5: Width

- [x] **P5.1** Lane-based and tag-based widths, with range checks (FR-5.1, FR-5.2, FR-5.7)
- [x] **P5.2** Road reserve measured from parcels (FR-5.3, FR-5.4)
- [x] **P5.3** Width fusion, check links and `bikeplan width summary` (FR-5.5, FR-5.6, FR-5.8)
- [x] **P11.1** NSW cadastre parcels and measured Bayside reserves (FR-10.1, FR-10.2, FR-10.8); moved up on 2026-10-08 so wide streets show their real width before projects are picked

## Phase R: Public report (ships with every release)

- [x] **R1.1** `bikeplan report` builds `report.html`, `figures.json`, the recipe data files and `SHA256SUMS` from the stages that exist, with `report.author` set for Bayside (FR-13.1, FR-1.10)
- [x] **R1.2** Figure links, the "How to check every number" appendix, and recipes that recompute each figure with plain Python (FR-13.2, FR-13.3)
- [x] **R1.3** Reading level, `VOICE.md` and layout checks on the report; the Bayside report as the artifact (FR-13.4, FR-13.5, FR-13.6)
- [x] **R1.5** The report map: stress layers, the all-ages switch, stations and schools, and the proposed changes switch, checked in headless Chromium (FR-13.9)
- [x] **R1.4** `scripts/release-report.sh <tag>` uploads the Bayside report to a release; the operator then adds the CI `release` workflow (FR-13.7)
- [x] **R1.6** Reports are deterministic: two builds with a different time zone, locale, hash seed, folder and clock give equal sums; fonts are inlined; the date is the snapshot date (FR-13.10)
- [x] **R1.7** `scripts/release.sh <tag>` builds every public report, the artifacts archive and the index, and uploads them to a release, copying unchanged reports forward; it replaces `scripts/release-report.sh`; the operator then adds the CI `release` workflow that runs on every merge (FR-13.7)
- [x] **R1.8** `scripts/release.sh` copies reports forward only from the release whose `index.html` names the commit `HEAD^`; when that release is missing it rebuilds, so a queued or skipped run can never copy a stale report (FR-13.7)
- [x] **R1.9** One report: `bikeplan run` and `bikeplan report` share one builder, which uses every stage the code has, with projects, sheets and the proposed changes switch (FR-13.12)
- [x] **R1.10** `checks.html` in every release: each requirement in plain words, how a councillor checks it, and this release's result (FR-13.11)
- [x] **R1.11** A small report: at most 8 MB for Bayside, with a slim merged map; detail moves to the data archive. The 2026-10-08 report was 106 MB (FR-13.13)
- [x] **R1.12** `checks.html` for councillors: plain steps that name what to open and what to see, and "met" only from checks on the release's own outputs (FR-13.14)

## Phase 6: Fit

- [x] **P6.1** Cross-sections and fix options with reasons (FR-6.1, FR-6.2, FR-6.3)
- [x] **P6.2** Robust flag and disruption counts (FR-6.4, FR-6.5)
- [x] **P6.3** Rescoring and choosing the fix; the six worked cases pass (FR-6.6, FR-6.7, FR-6.9)
- [x] **P6.4** Junction fixes and `bikeplan fit summary` (FR-6.8, FR-6.10)
- [x] **P6.5** Separated lanes first: where one fits, it wins over a 30 km/h quiet street; a quiet street is the fallback, marked as needing speed approval (FR-6.11)

## Phase 7: Access

- [x] **P7.1** Places from OSM, with town centres (FR-7.1, FR-7.2)
- [x] **P7.2** Snapping, and homes from population units (FR-7.3, FR-7.4, FR-7.9)
- [x] **P7.3** Any-route reach and safe reach (FR-7.5, FR-7.6)
- [x] **P7.4** Scores and `bikeplan access`; the Bayside baseline as the artifact (FR-7.7, FR-7.8)
- [x] **P7.5** The last-leg allowance: a trip may start on up to `last_leg_m` (default 200 m) of calm local street from home (FR-7.11, FR-1.13)

## Phase 8: Propose

- [x] **P8.1** Planning network and trip values (FR-8.1, FR-8.2)
- [x] **P8.2** Route fixes from planned routes (FR-8.3, FR-8.7)
- [x] **P8.3** Greedy picks with exact gains (FR-8.4, FR-8.5)
- [x] **P8.5** Neighbourhood and corridor projects in the candidate pool (FR-8.11)
- [x] **P8.6** Bayside with the shipped region file gives projects and a higher score; `bikeplan verify` fails a run with candidates but no project (FR-8.12)
- [x] **P8.4** Project records, `bikeplan propose`, fast updates and stable output (FR-8.6, FR-8.8, FR-8.9, FR-8.10); reopened on 2026-10-08 because its proof lowered `min_gain`; done once P8.6 passes with the shipped file
- [x] **P8.7** The trade-off curve: picks carried past `min_gain`, three disruption scenarios and a recommended stop, in `frontier.json` (FR-8.13, FR-8.14)
- [x] **R1.13** The report's "how much change" slider, scenario switch and access-against-disruption chart, driving the map and totals (FR-13.15)
- [x] **R1.14** Round every number the report shows as FR-9.2 says: people as whole numbers, disruption to 0.1. The pr98 report shows `5845.447969574286` people and a score of `298.330637` (FR-9.2, FR-13.15)
- [x] **P8.8** The recommended stop compares each pick with the best pick so far, and the curve runs to 150 picks; the report says when the cap was reached. In pr98 the stop sat at step 59 of 60 (FR-8.13, FR-8.14)

## Phase 9: Run, report and verify

- [x] **P9.1** The test grid region and snapshot, with every hand-worked fact as a test (FR-11.3)
- [x] **P9.2** `bikeplan run` offline, with stable bytes (FR-9.1, FR-9.2, FR-11.6, NFR-2)
- [x] **P9.3** HTML report with map, method, assumptions, credits and rebuild commands (FR-9.3, FR-9.6, FR-9.7, NFR-7)
- [x] **P9.4** Project sheets with cross-section drawings (FR-9.4)
- [x] **P9.5** `bikeplan verify` (FR-9.5)

## Phase V: Review a route or a plan

- [x] **V1.1** Route files in, map matching with `mappymatch`, and `bikeplan region corridor` (FR-14.1, FR-14.2, FR-14.3)
- [x] **V1.2** Route figures, breaks, crossings, and gate and opening-hours flags (FR-14.4, FR-14.5, FR-14.10)
- [x] **V1.3** Copernicus GLO-30 elevation adapter and steep stretch flags (FR-14.9)
- [x] **V1.4** Fixes, disruption and access value along a route, and claim verdicts (FR-14.6, FR-14.7)
- [x] **V1.5** The review report, with the route layer and right of reply (FR-14.8)
- [x] **V1.6** Corridor candidates in `bikeplan propose` (FR-14.11)
- [ ] **V1.7** Track: RideWithGPS trip 351728076 (`https://ridewithgps.com/trips/351728076.json`, public, 15.4 km, 452 points; keep it under `data/private/`). Bayside pilot: review CycleSydney Ride 22 from its public RideWithGPS track, as a private review under `data/private/` (FR-14.1, FR-14.7, FR-14.8, FR-14.12)

## Phase 10: End to end

- [ ] **P10.1** [proof] [reasoning] Two runs match byte for byte, for the test grid and for Bayside (FR-11.5, NFR-1)
- [ ] **P10.2** [reasoning] `scripts/e2e.sh` runs Bayside end to end within the time and memory limits; the operator then adds the CI `e2e` job (FR-11.7, NFR-3)
- [ ] **P10.3** [reasoning] Cambridge snapshots, runs and verifies with no code change (FR-11.8, NFR-6)
- [ ] **P10.4** [reasoning] `bikeplan region new` and legal default speeds by country, so any council or city can start from one command (FR-1.11, FR-1.12)

## Phase 11: Australian adapters

- [ ] **P11.4** [reasoning] TfNSW crash counts on project sheets (FR-10.5)
- [ ] **P11.5** [reasoning] ABS mesh block population (FR-10.6)
- [ ] **P11.6** [reasoning] Official school and aged care lists (FR-10.7)

## Phase 12: Validation and the Bayside report

- [ ] **P12.1** [reasoning] Observed, inferred, default and missing inputs by class and project, with dated sources (FR-12.1, FR-15.9)
- [ ] **P12.2** [reasoning] Sensitivity, pool-size checks and linked-fix toy optimum (FR-12.2, FR-15.10)
- [ ] **P12.3** [reasoning] Council benchmark overlap with route status and source uncertainty (FR-12.3, FR-12.4, FR-15.13)
- [ ] **P12.4** [reasoning] Bayside release and README with rebuilt figures, status, quick start and limits (FR-12.5, FR-15.19)

## Council delivery and wider proof

- [ ] **Q2.1** [reasoning] Validate official joins, population scope and real destination entrances after the Australian adapters ship (FR-15.11)
- [ ] **Q2.2** [reasoning] Field audit schema, template and model comparison; if observations are unavailable, keep the observation task separate and open (FR-15.12)
- [ ] **Q2.3** 👤 Field observations for a diverse street and crossing sample; only mark done with sourced real measurements (FR-15.12)
- [ ] **Q2.5** [reasoning] Sourced aggregated access and gaps by age and households without cars, with coverage and units (FR-15.15)
- [ ] **Q2.6** [reasoning] Traffic-side profiles and mirrored street fixtures; fresh Bayside and Cambridge proof with shipped inputs (FR-15.17)
- [ ] **Q2.7** [reasoning] EW6 or Mascot-Eastlakes pilot: sourced route options, complete trips, space changes, cost uncertainty and a concrete council ask (FR-15.13, FR-15.14, FR-15.19)
