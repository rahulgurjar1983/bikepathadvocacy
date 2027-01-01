# Spec 22: Route truth

## Purpose

This work is for independence: children, older people and people with a disability who cannot drive should be able to get to school, shops and stations on their own. The person comes first, then the route. A plan that overlooks a path people already ride fails that person, so the plan is checked against routes that local people have confirmed.


## 1. Problem

The owner found one fault by eye on 1 January 2027 and approved fixing all of its kind, for all 33 councils. The maps of the 33 live councils were read with scripts, and each fault below was checked on them.

| Fault | Found | Real |
|-------|-------|------|
| Camden: Gregory Hills Public School to St Gregory's College. A shared path of about 1,470 m (OSM ways 1083925056, 1112592973, 1112254798, 1087465331, 1087465327, 1087465318) is left after 54 m. The plan follows the path along Gregory Hills Drive (about 1,496 m), which needs four signal spots. | Way tags read from the Camden snapshot: all six are `highway=cycleway`, `bicycle=designated`, paved. | Yes |
| `link_weight` gives a path length times 0.5 whatever its crossings. One Steiner tree serves every place. So crossing cost is invisible when the route is chosen. | `src/bikeplan/options.py` | Yes |
| 129 works of 150 m or more lie within 30 m of a bike path for 70% of their length: 51.7 km of 1,350 km of works, and 2,478 parking spaces. Liverpool 10.7 km, Northern Beaches 8.2 km, Penrith 6.7 km, Campbelltown 5.7 km. The "34 examples" were not reproduced: the top six per council hold 78. | `/tmp/eyeball/scan.py` and `/tmp/rt/why.py` on the 33 maps | Yes |
| Places pin to the nearest bike-legal node. Gates are read for the review only (`gate_points`). Node 6127473336 is `barrier=gate`, `locked=yes`, `access=destination`. Way 1297290990 is `informal=yes`, `surface=unpaved`, `trail_visibility=bad`. It has no `access=private` tag, so the private-land claim is not proven by OSM. | Camden snapshot | Yes, with that limit |
| 22 ferry wharves count as stations (Northern Beaches 15, Hornsby 3, Parramatta 2, Sutherland 1, Woollahra 1). `amenity=ferry_terminal` is in `STATION_TAGS`. | `access.py`; maps | Yes |
| "All ages today on my pick": Camden 345.6 km, lines drawn 51.5 km. All councils 6,787 km against 550 km. The figure is `stages.today.km`, the modelled all-ages km of the whole council. The report tile "km of routes for all ages" shows the same figure. The whole Camden pick drawn is 72.4 km (51.5 today, 20.4 works, 0.1 not fixed, 0.4 spots), not 77. | maps | Yes, in map and report |
| 699 spots; 501 when spots within 35 m join. | `scan.py` | Yes |
| One name takes every touching path: Camden Valley Way cycleway 167 km, Smalls Creek Shared Path 122 km, M7 Cycleway 111 km (Blacktown), West Cliff Fire Trail 90 km. | maps | Yes |
| Fire trails count as bike paths, by name: Blue Mountains 198 of 294 km, Sutherland 138 of 242, Wollondilly 136 of 186, Northern Beaches 119 of 249. | `v.py` | Yes, as a name-based lower bound |
| 501 of 7,315 street changes have parts more than 500 m apart. 318 are "unnamed". "unnamed path road" in Camden spans 5 km. | `v.py` | Yes |
| Visible "unnamed path road"; the search box offers "Try unnamed path road" in Blue Mountains and Ryde. | maps | Yes |
| Council view: no suburb or street names, no key on the map. Spot badges cover school markers. | screenshots of Camden and Northern Beaches | Yes at council zoom. The zoomed screenshots did not reach a closer view, so names at close zoom are not confirmed. |
| "Northern Beaches's streets", "Blue Mountains's". | `map_template.html` line 114 | Yes |

## 2. Goal

Each plan draws a route a person would ride. It chooses a route by what it costs to build and to cross. It says what is unknown. It never invents a gate, a right of way or an owner's consent. Its labels say what they measure.

## 3. Terms

| Term | Meaning |
|------|---------|
| Crossing metres | The build cost of a spot divided by the cost of 1 m of short path, read from `references/cost-rates.yaml`. Signals 1,500,000 / 900 = 1,667 m. Raised zebra 100,000 / 900 = 111 m. |
| Work metres | The build cost of one metre of a fix divided by 900, times its length. Road diet 1,500,000 per km is 1.67 m per metre. Quietway 350,000 per km is 0.39 m. |
| Effective length | `length × stress factor` (and × 0.5 for a path under Corridors first) + work metres + crossing metres. |
| Usable path | A bike path today (FR-22.4) that is paved, at least the profile's minimum width or of unknown width, bike-legal, and joined to the network. |
| Site | A school, college or university area: its OSM polygon, or else its point. |
| Entry | A bike-legal node within `snap_max_m` of the site edge, or a confirmed entrance. |
| Gate | A node with `barrier` of `gate`, `lift_gate`, `swing_gate` or `bollard`. Open: no `locked`, `access` of `yes` or `permissive`. Closed: `locked=yes` or `access` of `private` or `no`. Unknown: any other tagging. |

## 4. Functional requirements

### FR-22: Route truth

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-22.1 | Labels say what they measure. Each km beside a layer label on the map page equals the drawn length of that layer's lines to 0.1 km. "All ages today on my pick" shows the drawn length of the pick's all-ages lines (`today_km`). The council figure stays in `stages.*.km`. Where the report or the map shows it, the label is "km of all-ages streets and paths in <area>", not "routes". `bikeplan checks` measures each layer count against its lines and fails on a gap over 0.1 km. | MUST |
| FR-22.2 | Possessive. A name that ends in "s" takes an apostrophe only: "Northern Beaches’ streets", "Blue Mountains’ streets". Other names take ’s. The mark is the typographic ’. One function serves the map page, the report and the letter. | MUST |
| FR-22.3 | No placeholder names. No visible text, search example, card heading or link label holds "unnamed". A street change or path with no name takes "<Kind> near <nearest named street within 50 m>", else "<Kind> in <suburb>". The search example is the first change with a real name, or the box says "Type a street name". Data keys keep their names. | MUST |
| FR-22.4 | Bike path today. A way counts only if it is `highway=cycleway`, or `path`, `footway`, `pedestrian` or `bridleway` with `bicycle` of `designated`, `yes` or `permissive`, or a road with `cycleway*=track`; and it has none of: `highway=track`, an unpaved `surface`, `informal=yes`, `trail_visibility` of `bad`, `poor` or `horrible`, `mtb:scale`. These ways go to a new layer "Unsealed tracks", off at load, with its own km. This amends the FR-21 term "Bike path today", which let `track` in. | MUST |
| FR-22.5 | One item per run. A path item is the ways of one name that touch within 3 m, end to end. An unnamed group joins a named item only if it is under 300 m and touches exactly one named item. Any other unnamed group is its own item (FR-22.3 names it). No item is longer than its own ways. | MUST |
| FR-22.6 | A street change is the works of one street, fix and stage whose lines chain with gaps of at most 100 m. Works farther apart are separate changes, each with its own ends and its own Google Maps ride link. Unnamed works never merge by placeholder; they chain by distance only. | MUST |
| FR-22.7 | Spots merge. Spots whose points chain within 35 m form one spot. It takes the dearest kind (signals over zebra over short path), one cost, one parking count (the largest, not the sum) and counts once in trips. Its card lists its crossings. | MUST |
| FR-22.8 | Crossings count in the choice of route. The choice uses effective length (section 3). A link's crossing metres are added for each spot the link needs, by its kind, and each link's work metres for the fix it needs. The same weights serve every option except Shortest. Weights come from `cost-rates.yaml`; no number is tuned to a council. | MUST |
| FR-22.9 | Existing path first. A link with no work costs no work metres, so a usable path beats a road that needs works unless the path is longer than the road by more than the work and crossing metres. After the tree is built, each work of 150 m or more with 70% of its length within 30 m of a usable path is either dropped (the path serves the same trips within 25% more distance) or kept with a printed reason: `path_unusable` (unpaved, narrower than the profile minimum, cut off from the network), `other_side` (no access from that side: the road has 3 or more lanes and the path is more than 12 m away, or no junction joins the path to the road within 100 m), `serves_places` (a place is reached only by the road) or `no_detour` (the path needs more than 25% extra distance). A path the audit finds unusable never removes a work: the work stays and prints its reason. The audit lists every such work with its reason. | MUST |
| FR-22.10 | Large sites. A place with a site takes every entry as a candidate, plus confirmed entrances. The tree joins the candidate with the lowest added effective length, with ties broken by node ID. A place with no site keeps the single nearest node, as now. | MUST |
| FR-22.11 | Gates and owners. A closed gate is never an entry and never part of a route. An unknown gate is an entry only when no open one serves the site, and the report says "gate not confirmed" for that place. When every entry of a site has a closed or unknown gate, the tool joins the place to the public side (the nearest bike-legal node outside the site, reached without passing a closed gate), flags it "gate not confirmed", and does not drop the place. The route ends there and the report never says the gate opens. The tool draws no new path over a way with `access` of `private` or `no`, over `informal=yes`, or over a site's own polygon. It flags an existing route over a closed or unknown gate. It never states a right of way or an owner's consent that no source gives. | MUST |
| FR-22.12 | Remote places. A ferry wharf is left out only when no bike-legal road or path joins it to the main network within `snap_max_m`, or when the only way is a track through a national park, nature reserve or protected area. A wharf on the street network stays. Any other place is left out only when its shortest bike-legal route to the nearest other joined place is longer than `max_trip_km`. An outside route (FR-17.1) never crosses a protected area. `place_type` is unchanged; the leaving out happens when places join. Each place left out is named in the report with its reason (FR-22.13). The build writes `wharves.csv` for all 22 wharves with the decision and the evidence; it must equal the table of section 7. | MUST |
| FR-22.13 | Say so. The coverage section lists the places left out, by reason and count, with names, and lists the places joined through an unknown gate. The number of left-out places is a figure with a command. | MUST |
| FR-22.14 | Before and after. `bikeplan compare` writes `compare.csv` for all 33 councils: routes km, cost, parking spaces, schools reached, trips, all-ages share, spots, and works beside a path, each before and after. Regression guard: no council loses a school that had a route, unless `left_out.json` names that school with a reason from FR-22.12 or FR-22.11. The guard fails hard. | MUST |
| FR-22.15 | Shortcut pass. The tree has no cycles, so it keeps one of two routes. After it is built, every usable path chain with no work and no spot is added to the plan when it shortens a trip between joined places by 10% or more, or removes a crossing spot from that trip. Such a chain is drawn as all-ages today on the pick, costs nothing, and trips use it. A link that needs works is never added this way. | MUST |

## 5. Acceptance cases and worked cases

| Case | Rule | Worked by hand |
|------|------|----------------|
| A1 | FR-22.8, FR-22.15 | Camden, Gregory Hills Public School to St Gregory's College, stress factor 1, Corridors first path factor 0.5. Direct path: 1,470 m, no spot (it crosses only local streets), effective 735 m. Gregory Hills Drive path: 1,496 m, effective 748 m, plus one merged signal crossing (FR-22.7, four spots in one chain) at 1,667 m: 2,415 m. The direct path wins by 2,415 - 735 = 1,680 m, about $1.5M of signals. Other trips that share the Drive path can keep the Drive branch in the tree only if they save more than 1,680 m between them. If they do, the tree holds the Drive branch and cannot also hold the direct one. FR-22.15 then adds the direct path, because it removes one signal crossing from the school trip (1,470 m against 1,496 m is only 1.7% shorter, so the crossing clause decides). The school trip uses the direct path, the map draws it as all-ages on my pick, and no work lies along it. |
| A2 | FR-22.9 | Road diet 1.64 km (Hoxton Park Road): work metres 1.64 × 1,667 = 2,733 m, effective 1,640 + 2,733 = 4,373 m. A usable path of 2.0 km beside it costs 2,000 m. The path wins. Expect: no road diet there, unless a reason is printed. |
| A3 | FR-22.9 | Same road, path 5.0 km long (detour 205%, over 25%): reason `no_detour`, the work stays and the audit names it. |
| A4 | FR-22.10 | A college with three entries whose added lengths are 900 m, 1,400 m and 1,100 m joins the 900 m one. With no site polygon, the nearest node is used (old behaviour). |
| A5 | FR-22.11, FR-22.10 | Node 6127473336 (`locked=yes`) is never an entry. The college joins the public end of the path by the college junction, flagged "gate not confirmed"; the report does not say the gate opens, and the school stays counted. Way 1297290990 gets no new-path work. If every entry of a site were closed, the school would still join the public side with the flag. |
| A6 | FR-22.12 | The 22 wharves give the decisions of section 7: 16 stay on evidence, 4 go on evidence, and 2 (Mackerel Beach, Paradise Beach) go or stay by the island test on the real build. A wharf 2.1 km from a road with no bike-legal link is left out; a wharf 100 m from a street in the main network stays. |
| A7 | FR-22.7 | Spots at 0 m, 20 m and 40 m along a road: gaps 20 and 20, so one spot. Signals once: $1.5M, not $4.5M. Spots at 0 m and 36 m: two spots. |
| A8 | FR-22.1 | Camden map: layer "All ages today on my pick" shows 51.5 km, and the council figure reads "345.6 km of all-ages streets and paths in Camden". |
| A9 | FR-22.2 | "Northern Beaches’ streets"; "Camden’s streets". |
| A10 | FR-22.3 | Blue Mountains and Ryde: the search box shows a real street name; no page text holds "unnamed". |
| A11 | FR-22.4 | Wollondilly: West Cliff Fire Trail (`highway=track`) leaves "Bike paths today" and lands in "Unsealed tracks". |
| A12 | FR-22.5 | Camden Valley Way cycleway falls from 167 km to the km of its own same-name chains. |
| A13 | FR-22.6 | A change of works 0.3 km and 2.0 km apart (gap over 100 m) is two changes, each with a ride link between its own ends. |
| A14 | FR-22.14 | A run that drops a school with a route and no reason exits 1 naming the school. |
| K1 | FR-22.19 | Cook Park Trail, Kyeemagh to Captain Cook Bridge (Bayside, confirmed by the owner, October 2026, PR #231): drawn in full as a bike path today, and used for a trip along the bay where it is the calm route. Usage data of 1 January 2027: the present plan uses 15% of its 18.3 km. |
| K2 | FR-22.19 | The Muddy Creek path towards Wolli Creek (Bayside, PR #231): drawn, and used for trips where it is the calm route. |
| K3 | FR-22.19 | The path under Bexley Road at Veron Road (Bayside, confirmed 28 December 2026, C1.14): the route has no crossing spot there. |
| K4 | FR-22.19 | Camden, Gregory Hills Public School to St Gregory's College (confirmed 1 January 2027): the trip uses the direct path of about 1,470 m (case A1). |
| K5 | FR-22.21 | Bayside, Motion 13.3: the 19 steps as an ordered list, pending until the concept layer exists. |
| K7 | FR-22.22 | Bexley North to Rockdale: shortest ride 3,572 m, our route about 5,400 m (1.51), limit 5,358 m: over, so a calm route within 1.5, else up to 2.0 with both lengths printed. |
| K8 | FR-22.25 | A concept route that is all-ages with its works and at most 10% longer than ours is followed and the report says so; otherwise both are shown with the reason. |
| K9 | FR-22.27 | The Bexley North to Kogarah route continues to Kogarah station across the Georges River line, labelled and counted apart. |
| K10 | FR-22.19 | Cooks River Cycleway (Inner West): open, found by usage data on 1 January 2027, still to be confirmed by a person. Is it shown, and is it used where it serves a trip. |
| K11 | FR-22.19 | Alexandra Canal Shared Path (Inner West): open, found by usage data on 1 January 2027, still to be confirmed by a person. Is it shown, and is it used where it serves a trip. |
| K12 | FR-22.19 | Bourke Road Cycleway (Sydney): open, found by usage data on 1 January 2027, still to be confirmed by a person. Is it shown, and is it used where it serves a trip. |
| K6 | FR-22.19 | An entry that fails makes `bikeplan checks` exit 1 and print its `id`. An entry with no `confirmed_by` or no `confirmed_on` fails the file, except an `open` entry found by usage data: it carries `found_by` and `found_on` in their place until a person confirms it. An entry asks whether the path is shown and whether it is used where it serves a trip; it does not demand use. |
| A15 | map legibility | At council zoom the map shows suburb names and an on-map key. At zoom 15, no spot badge covers more than 30% of a school marker (measured in headless Chromium). |

The toy tests use the fixtures of the old tests, so an old test sees no new cost unless its fixture gives a link a spot or a fix cost.

## 6. Why works lie beside existing paths (fault 2)

Measured on the 33 maps (`/tmp/rt/why.py`, `/tmp/rt/why2.py`), 129 works, 51.7 km:

- By the option the council's pick uses: Main roads with separation 74% (38.2 km, 11 councils), Corridors first 14% (7.0 km, 15 councils), Calm streets 11% (5.9 km), Shortest 1%.
- By geometry: path not on the pick and within 12 m 49.5%; path not on the pick, 12 to 30 m away 34.6%; the path is also on the pick 10.2%; a new path proposed beside an existing one 5.7%.
- By path kind: a trail-like name 13% (6.9 km); a crossing spot nearby 3%; nothing in the map data 84%.

Cause, from `link_weight` in `options.py`: under Main roads with separation a road that can be separated costs its bare length, exactly like an LTS 1 path. A path with any crossing stress (LTS 2 or more) costs 1.2 to 6 times more. So a fixable road beats a path, and build cost is in no weight. Under Corridors first the path gets 0.5, yet the tree still serves each place by the cheapest branch, and crossings cost nothing. Some works are right: a narrow or unpaved path, or the far side of a wide road. FR-22.9 keeps those with a printed reason. What the map data cannot split further (the 84%) the first audit row reports from the real build.

## 7. The 22 wharves

Evidence: an Overpass query of 1 January 2027 for highways within 250 m of each wharf point on the live maps. The rule is FR-22.12: a wharf stays when a bike-legal road or path reaches the main network within 300 m.

| Decision | Wharves (nearest road, metres) |
|----------|--------------------------------|
| Stay (16) | Berowra Waters Ferry Berowra Ramp (37), Berrilee Ramp (11), Brooklyn (19), Palm Beach (103), Careel Bay (190), Taylors Point (11), Browns Bay (242), Bayview (8), Newport (57), Salt Pan (34), Church Point (34), Seaplane (185), Parramatta (61), Rydalmere (18), Rose Bay (10), Ferry to La Perouse (171, and the Monument Track cycleway at 95) |
| Left out, no road or bike-legal link within 250 m (4) | The Basin (footway only), Bonnie Doon (footway only), Halls Wharf (steps only), Lovett Bay (path only) |
| Island test decides (2) | Mackerel Beach (Monash Avenue, 148 m, a village street), Paradise Beach (Paradise Avenue, 180 m). Left out if that street is cut off from the main network; the build's `wharves.csv` says. |

A build that disagrees with this table stops the row and names the wharf in `AGENT_NOTES.md`. The evidence does not test connection to the main network, so the island test on the real build is the proof.

## 8. Method, and why not a home-made one

The tree stays a Steiner tree (networkx, Mehlhorn), the standard method for the cheapest connected network. Steinacker et al. (Nature Computational Science, 2022) show the lowest-budget connected bike network is a spanning tree, and add crossing and turn penalties to the cyclist preference graph. That is what FR-22.8 does. Routing tools such as Valhalla and BRouter price crossings the same way. No source puts crossing penalties inside the Steiner term itself; this spec prices them as edge weights, so the networkx call does not change. Large sites are a group Steiner problem (join one node from a group). It is NP-hard, so FR-22.10 uses the greedy choice above, which is deterministic.

## 9. Figures expected to move

Routes km, cost, parking spaces, schools reached, trips, all-ages share and spots change in every council that has a crossing, a work beside a path or a left-out wharf. Routes shorten where a direct path replaces a road; cost falls where works beside paths go; spots fall by about 200 of 699; parking falls with the works beside paths (2,478 spaces at most). Schools and trips may fall only through FR-22.11 and FR-22.12. Hero tiles and the map label change their words, not their meaning, except the map layer count (345.6 to 51.5 km in Camden). `compare.csv` (FR-22.14) measures every one.

## 10. Old tests that clash

CLAUDE.md: a test is never changed only to make it pass. Three old tests may change, and only as set out here. Every other check in them stays. A turn that finds any other clash stops, and names the test and the assertion in `AGENT_NOTES.md`. Route and figure tests are never amended.

1. `tests/test_map_page.py::test_fr21_3_street_changes_join_the_works_of_one_street_fix_and_stage` (row W2.4, FR-22.6). Old assertion: the changes are `[("ash-street-quietway-1", "Ash Street", "quietway", 1), ("ash-street-quietway-2", "Ash Street", "quietway", 2)]`, the first has `(km, park, lane, slow) == (5.0, 6, 0.4, 0.3)` and `len(first["lines"]) == 2`. Why it is a fault: work 0 of Ash Street lies at (151.11, -33.91) and work 3 at (151.2, -33.8), about 15 km apart, and the old code joins them into one change, which is fault 9. Hand count: the stage 1 works are 4.0 km (park 4) and 1.0 km (park 2, lane 0.4, slow 0.3), over 100 m apart, so they are two changes; stage 2 holds 0.5 km (park 1). Sorted by stage then km, the ids are `ash-street-quietway-1`, `ash-street-quietway-1-2`, `ash-street-quietway-2`. New expected: three changes; the first is `(4.0, 4, 0.0, 0.0)` with 1 line, the second `(1.0, 2, 0.4, 0.3)` with 1 line, the third `(0.5, 1)`.
2. `tests/test_spots.py::test_fr20_2_two_spots_on_one_street_stay_two_works` (row W2.6, FR-22.7). Old assertions: `[work["fix"] for work in works] == ["raised_zebra_crossing"] * 2` and `[len(work["links"]) for work in works] == [1, 1]`. Why it is a fault: side streets 3 and 4 join the same main street at node 0, so both spots lie at (0, 0), 0 m apart. Two spots on one crossing, each with its own cost, is fault 6. Hand count: gap 0 m, under 35 m, so one spot, one zebra crossing, one work holding both links. New expected: `["raised_zebra_crossing"]` and `[2]`. The name stays, as CLAUDE.md requires.

3. `tests/test_map_page.py::test_fr21_3_the_page_draws_every_layer_with_no_network` (row W2.1, FR-22.1; owner's ruling of 1 January 2027, the third and last named test). Old assertion: the third entry of `counts` is `f"{data['stages']['today']['km']:.1f} km"`. Why it is a fault: it compares the label of the layer "All ages today on my pick" with the whole council's figure, not with the lines drawn for that layer; this is the false total the owner saw. Hand count: the fixture draws one line from (151.1, -33.9) to (151.101, -33.899), 0.001 degrees of latitude (111 m) and 0.001 degrees of longitude (92 m), about 144 m, so 0.1 km drawn against the old 0.0. New expected: the third entry is the sum of the lengths of the lines in `data["today"]`, worked out inside the test, formatted to 0.1 km (0.1 km), and never copied from a field the code fills. Only that one list entry changes. The labels, the other eight counts and every other check in the test stay byte for byte. A second new test plants a figure that differs from the drawn length by 0.2 km, and `bikeplan checks` must fail on it. The commit body carries `Amends: test_fr21_3_the_page_draws_every_layer_with_no_network per FR-22.1`.

`tests/test_paths_today.py::test_fr21_1_ways_with_one_name_and_the_unnamed_way_they_touch_form_one_item` does not change. Hand count: the unnamed tail runs from 151.1550 to 151.1570 at latitude -33.947, 0.002 degrees x 92,300 m = 185 m, under 300 m, and it touches only Bay Trail. FR-22.5 keeps it in the item, so the old expected km stands. No fixture uses `highway=track`, and `cycleway:left=track` on a road stays a path.

These stay intact and must pass unchanged, because their fixtures carry no cost rows and so add no work or crossing metres: `test_network_options.py` (`test_fr17_2_each_option_is_connected_holds_every_place_and_takes_its_own_road`, `test_fr17_2_the_stress_factor_sets_the_calm_weight`, `test_fr17_2_a_link_with_no_fix_costs_the_no_fix_factor_more`, `test_fr17_3_shuffled_input_order_gives_the_same_links`), `test_corridors_first.py::test_fr18_6_corridors_first_takes_the_paved_path_where_calm_streets_take_the_road`, `test_access_places.py` (ferry_terminal stays a station), `test_snap_main_part.py`, `test_network_outside.py`, `test_access_homes.py`, the other `test_spots.py::test_fr20_2_*`, `test_wording_safe.py::test_fr21_9_the_search_example_is_a_street_change_and_lists_a_result`, `test_page_five_minutes.py::test_fr20_1_*` (values stay; only labels change) and `test_checks_audit.py::test_fr17_15_an_unnamed_street_in_the_ask_fails`. Tests on the same fixtures that count spots or changes (`test_stage_cost.py` with `n_spots == 2`, other `rich_pick` users in `test_map_page.py`) are run; a failure there stops the row.

The ruling of section 12 amends no old test. FR-22.16 is a new pass after `build_options` and `fit.choose`, so `test_network_options.py`, `test_fit_free_separation.py::test_fr17_6_free_separated_fix_beats_a_cheaper_quietway`, `test_fit_separation.py` and `test_network_report.py::test_fr17_8_*` stay intact. Tests that run the whole options pipeline on a fixture with a school and a main road (`test_edition.py`, `test_network_blockers.py`, `test_ladder_least.py`, `test_report_page.py`) are run by the row; a clash with an exact value there stops the row and is named in `AGENT_NOTES.md`. The `bikeplan run` summary tests (`test_run.py`, scores 25.0 and 100.0) use the spec 9 pipeline, which this pass does not touch.

## 11. Loop work

Rows W2.1 to W2.13, K2.1 and K2.2 in `PROGRESS.md`, in order. Each proves its claim on Camden and on two councils of a different kind: a coastal and water one (Northern Beaches, with wharves and bush), a bush one (Blue Mountains) or a dense inner one (Inner West). Real builds run on GitHub.

## 12. The owner's ruling on school trips (1 January 2027)

The owner ruled on route choice for a trip with a school at either end. In order: (1) an existing off-road path that passes the all-ages test; (2) a quiet street at 30 km/h, existing or made so by the quietway fix; (3) a protected lane on a main road, only when no calm route exists or the calmest one is more than twice as long as the route by the main road. His reason: feeling safe is worth much more than five extra minutes. The limit of 100% longer is his decision. It is not a research figure. It lives in the profile as `network.calm_detour_max: 2.0`, with the source "owner's ruling, 1 January 2027; not a research figure".

### Definitions, from data the tool already has

- Main road link: `highway` of `secondary`, `primary` or `trunk` (and their `_link` roads), or a road function in `network.state_functions` (PrimaryRoad, ArterialRoad), or `lanes_total` of 3 or more, or `speed_kmh` over 50 (the limit FR-20.2 already uses for a zebra crossing). A tertiary road is a main road only through its lanes or speed.
- Calm link: an off-road path that passes the all-ages test, or a street that passes the all-ages mixed-traffic test of the profile (`aaa.mixed_traffic`: speed and traffic under the profile's limits), or a street with a `quietway` fix in the plan (30 km/h). A painted lane is never calm, even where the profile counts it as all-ages. A main road link is never calm.
- Calm route: a route whose links are all calm, plus at most `fit.spot_max_m` (100 m) in total along main road links. That allowance holds only for a link that ends at a crossing spot or at the place's entry, so a route can reach a proper crossing or a school gate that fronts the road. Reason: a crossing has to start at the kerb and a gate sits where it sits. A longer run along the road is a main road route, so rules 1 and 2 cannot be met by hugging a main road.
- Crossing a main road at a proper crossing is a crossing spot, not main road length. It costs its crossing metres (FR-22.8) and nothing more here.
- School trip: a trip with a place of type `school` at either end. Other trips keep FR-22.8 and FR-22.9.
- Route type of a trip, after the plan's works: "main road lane" if any link beyond the allowance is a main road link; else "quiet street" if any link is a calm street; else "path".

### Rules

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-22.16 | Calm first for school trips. After the tree and the shortcut pass (FR-22.15), each school trip is checked in trip-ID order. Its main route is the shortest route in the plan's links after works. If that route is a path or quiet street route, it stands. If it is a main road lane route, find the calmest route: the shortest route over calm links only, with the allowance above, over the whole bike-legal network with works made. Let `main` be the main route's length and `calm` the calm route's length. If `calm` is at most `network.calm_detour_max` times `main`, the plan uses the calm route: its quietway works join the plan, and the main road work is dropped unless another trip still needs it. If `calm` is more, or no calm route exists, the trip keeps the main road route and its reason is printed. A calm route that passes `network.max_trip_km` while the main route does not keeps the main road route, reason "the calm route is N m, over the trip limit". Both lengths are the route between the same two joined points, with works built. After all trips, links that no trip uses are removed, so the plan never builds both. | MUST |
| FR-22.17 | Say so. Each main road lane that stays on a school trip prints its reason in the report: "no calm route", or "the calm route is N times as long" with both lengths in metres. The report says how many school trips go by path, by quiet street and by main road lane, and the extra distance calm routes cost a family (the middle and the longest, in metres). It says in its limits that the tool does not count driveways or side streets along a protected lane. It never calls a quiet street safe. | MUST |
| FR-22.18 | One named setting. `network.calm_detour_max` is in both shipped profiles as a number with its source, default 2.0. A value below 1 fails the profile. | MUST |
| FR-22.19 | Known routes. `references/known-routes.yaml` holds real trips and paths that a plan must get right. Each entry has: `id`, `council`, the two ends, the path or street a local person would use, what must hold (`shown`, `used_for_trip`, `no_crossing_spot` or `follows_route`), `confirmed_by`, `confirmed_on` and `source`. `bikeplan checks` reads the file on every release build and in the `site` build (it already runs there), and exits 1 naming the entry's `id` and the failed expectation. The tool is not tuned to an entry. A failure means a general rule is wrong, and the row fixes the rule. Nothing is skipped: a missing file, an entry for a council with no build, or an unreadable entry fails hard. An entry whose rule is not built yet carries `status: open` and `closes_in: <row>`. The check prints it as OPEN and counts it. It exits 1 if that row is marked done while the entry is still open, and it exits 1 when an open entry passes without being set to `holds`. An open entry with `found_by` (found by usage data, no person has confirmed it) that passes prints OPEN with the words "found by usage data, not confirmed" and does not exit 1; the entry turns to `holds` only when a person sets `confirmed_by` and `confirmed_on`. The `site` build copies `paths.json` beside each report so `shown` is measured there too. | MUST |
| FR-22.20 | Entries from the public. A person can propose an entry through "Tell me what is wrong" on the home page. The issue form asks for the council, the two ends, the route, and a source. An entry enters the file only with a named confirmer and a date, and is never added by the tool. | MUST |
| FR-22.21 | The Motion 13.3 route is entry `bayside-motion-13-3` of the known routes file, as the ordered list of the 19 numbered steps of the agenda concept map (Shaw Street to Frys Reserve, section 13), each a named street or point written in our own words, with the status "concept in a council agenda, not an approved design" and the source: the council's agenda link and the date 26 August 2026. The agenda link is not confirmed public (the minutes are at https://infoweb.bayside.nsw.gov.au/Open/2026/08/CO_26082026_MIN_5120.PDF, read only through a search snippet), so until it is, the source names the meeting (Bayside Council ordinary meeting, 26 August 2026), the item (13.3) and the date. The image and its drawing are never copied or redrawn; street names and the order of steps are facts. Steps with no point or street match are `unresolved`. The check passes when the concept layer (FR-22.24) is built and every step has a verdict (FR-22.26); until then it is listed as pending, not passed. The report names no person and does not say the concept is approved. The interim comparison is `/home/oem/claude/bikepath-growth/corridor-check.md`. | MUST |

### Which rule wins

| Older rule | What wins for a school trip | What it still covers |
|------------|-----------------------------|----------------------|
| FR-17.2 "Main roads with separation" weight | FR-22.16 wins after the tree. The option still builds its tree, but each school trip is checked and may leave the main road. | The tree of the option; every trip between other places. |
| FR-17.6 `fit.prefer_separation` (owner, 8 October 2026) | On a link of a calm school route that is not a main road, the plan takes the `quietway` fix even where a free separated fix fits, because rule 2 asks for a 30 km/h street. The change is made in the plan, not in `fit.choose`. | Every link on a main road, every link on no school route, and all trips between other places. |
| FR-17.8 highest score picks the option | Stays. The score is now computed after FR-22.16, so it counts the calm routes. Scores may fall; that is accepted. | The choice among options and the recommended step. |
| FR-22.8, FR-22.9 | Rule 3 is the only ranked cut. Between rules 1 and 2 the choice stays effective length (FR-22.8) with the option's path factor, because the ruling sets no limit there. | All trips between other places. |
| FR-22.9 and the Camden case | Hold. The Camden school trip is a path route, so it stands under FR-22.16 and FR-22.15. | |

### Method

Detour-bounded routing on a low-stress subgraph is the standard way to test connectivity: Mekuria, Furth and Nixon (2012) run a shortest path on the links up to a chosen stress level, and compare it with the shortest path on the whole network by a detour ratio. FR-22.16 does the same with networkx Dijkstra on two graphs: the calm subgraph and the full plan graph. The owner's ratio of 2.0 replaces their 1.25. No new algorithm is written.

### Worked cases (same school trip, both routes after works)

| Case | Numbers | Result |
|------|---------|--------|
| B1 calm at 1.9 times | Main road route 1,000 m. Calm route 1,900 m. Ratio 1.9, not over 2.0. | The calm route is used. The family rides 900 m more. The protected lane work is dropped unless another trip needs it. |
| B2 calm at 2.1 times | Main road route 1,000 m. Calm route 2,100 m. Ratio 2.1. | The main road lane stays. Report: "the calm route is 2.1 times as long (2,100 m against 1,000 m)". |
| B3 no calm route | No all-calm route reaches the school, even with 100 m along the road. | The main road lane stays. Report: "no calm route". |
| B4 trip limit | Main road route 4,500 m; calm route 5,200 m (ratio 1.16). | The main road route stays. Report: "the calm route is 5,200 m, over the trip limit". |
| B5 allowance | The school gate fronts a main road and the last 60 m of an otherwise calm route run along it to the gate. | 60 m is within 100 m, so the route is calm. With 140 m it is a main road route. |

### Before and after

`compare.csv` (FR-22.14) gains these columns, each before and after: school trips by route type (path, quiet street, main road lane), main road lane km on school trips, longest and middle extra distance, schools joined, score, cost and parking. Scores may fall. No school may lose its route without a printed reason. Proof councils: Inner West, Penrith and Northern Beaches (all three now pick "Main roads with separation") and Camden.

### What the data cannot support

- Children. Teschke et al. 2012 (PMC3519333) found protected tracks 0.11, local streets 0.51, relative to major streets with parked cars. Harris et al. 2013 (PMC3786647) found junctions of two local streets 0.19 against two major streets, and speeds under 30 km/h 0.52. Both studied adults. Neither compares the two choices for children.
- The 100%. It is the owner's decision, not a measured value.
- 30 km/h. Posted limits are mostly unmapped. The tool uses its AAA mixed-traffic test, where the speed and traffic are often assumed, and the quietway fix, which needs speed approval. A street is never called safe.
- Main road. The definition is a proxy from road class, function, lanes and speed.
- Protected lanes. Driveways and side streets along a lane are not counted. Row W2.12 studies them later; no number is invented for them.
- Between a path and a quiet street the ruling gives an order but no limit. The spec uses effective length. The owner may want a limit.

## 13. Why our pick misses Motion 13.3, and the council concept

Motion 13.3 of Bayside Council passed a first step on 26 August 2026 for "Rockdale, Banksia and Carlton to Bexley North". Its concept map is a page of the public agenda of that date ("Bexley North to Rockdale/Kogarah. Pre-visualisation of route connectivity and supportive infrastructure, JUN 2026"). It is a concept in a council agenda, not an approved design. The council news item of 31 August says a feasibility project for Priority Route EW6, or a similar route, goes into the Draft Operational Plan 2027/28. The nearest thing to a built route should not be missing from a plan for people who cannot drive.

The comparison with the live Bayside plan is in `/home/oem/claude/bikepath-growth/corridor-check.md` (1 January 2027, estimates by another agent, marked where unverified). The plan covers Shaw Street, Coldwell Lane, Highgate Street, Waltz Street and parts of others. It misses Oliver, Dunmore and Robertson Streets, Seaforth Park, the Preddys Road crossing and the diagonal crossing at Forest Road. Its way from Bexley North to Rockdale is about 5.4 km against 2.6 km in a straight line, a ratio of 2.08.

### General causes, and the rule that covers each

| Cause | Covered by |
|-------|------------|
| The tree minimises total length over all places and puts no limit on the detour of one trip. A trip between two neighbouring centres takes whatever path the tree has. | Not covered before. New FR-22.22, measured against the shortest bike-legal ride. |
| A park with paths that are not mapped as bike-legal joins nothing. Seaforth Park has none the tool can use. | FR-22.23: the council concept supplies candidate links, flagged "not mapped as bike-legal; council decision". |
| Crossings are free in the choice, so a route that avoids Preddys Road or Forest Road looks no worse. | FR-22.8. |
| An existing path (Preddys Road path) is not used. | FR-22.9, FR-22.15. |
| Very wide streets (Oliver, Dunmore) and lanes (Robertson) get no work because the option weights send the tree elsewhere. | FR-22.23 and FR-22.24: the concept is its own option. |
| The route crosses the council boundary (Kogarah, Carlton are Georges River). | FR-22.27. |

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-22.22 | Detour limit for trips between neighbouring centres and stations. The ride for comparison is the shortest bike-legal ride between the same two joined points, not the straight line, because rivers, rail lines and hills make a straight line unfair. The route of such a trip may be at most `network.trip_detour_max` times that ride, default 1.5. The setting is one named number in the profile with the source "assumption: the project's, not research". After the tree, a trip over the limit gets the shortest calm route, by effective length, within the limit; its links and works join the plan and the report names the trip. Where the only calm route is longer, or no calm route lies within 1.5, the owner's ruling for school trips decides: a calm route up to `network.calm_detour_max` (2.0) times the shortest ride is used, and the report prints both lengths. With none within 2.0 the trip keeps its route and the report prints the ratio. This extends FR-22.15 from no-work paths to routes that need works. | MUST |
| FR-22.23 | Council concepts as input. A reference file per council, `references/<region id>-council-concepts.yaml`, in the form of the council plan file. Each concept has `title`, `document`, `publisher`, `url`, `published`, `read_on`, `status` (for example `concept in a council agenda, not an approved design`), `licence` (or `unknown`, and then the owner confirms), and an ordered list of steps. A step has `order`, `name`, `kind` (`street`, `path`, `crossing`, `park_path`), `treatment` (`quietway`, `separated`, `shared_path`, `crossing`, `liaise`), `note`, and either a street name to match in OpenStreetMap or a `point`. A step that cannot be matched is listed as unresolved, never guessed. No code names Bayside. | MUST |
| FR-22.24 | The concept as a layer and an option. The map page and the report draw the concept as its own layer, off at load, and add "Council concept" as one more option. Its links are the matched streets and paths. A `separated` step takes the fit of that street, a `shared_path` in a park is a candidate link (FR-22.23), a `crossing` is a spot. It is rated, costed and counted by the same rules as the other options, and listed beside them. | MUST |
| FR-22.25 | Follow the concept when equal. For each trip the concept opens, where the concept route is all-ages with its works and at most `network.concept_follow_tolerance` (0.10, the owner's decision, 1 January 2027) longer than the plan's route, the plan follows the concept and says so: council has begun to act on it. The crossings and steps of each route are printed beside it. Where the pick is calmer (less main road length) or shorter by more than that, the report shows both routes and says why. | MUST |
| FR-22.26 | Street by street. The report lists each step of each concept with a verdict (`follows`, `partly`, `differs`, `unresolved`) and the reason, and the trips it opens: for Bayside, Bexley North station to Rockdale and Kogarah stations, and every school within 200 m of the route, with each trip's length and all-ages result for the pick and for the concept. It says the concept is not an approved design. | MUST |
| FR-22.27 | Across the line. A step that ends in another council's area (Kogarah and Carlton, in Georges River) continues as an outside route (FR-17.1), drawn to the station and labelled "in Georges River Council's area; its plan is separate". Those places are counted apart from the council's own figures and link to the other council's report when it exists. | MUST |

### Worked case (FR-22.22), Bexley North to Rockdale station

Measured on the OpenStreetMap network of 1 January 2027 (Overpass, bike-legal ways only: no motorway, no steps, no footway or path without a bicycle tag that allows bikes):

| Length | Metres | Ratio to the shortest ride |
|--------|--------|----------------------------|
| Straight line | 2,676 | 0.75 (not used) |
| Shortest bike-legal ride | 3,572 | 1.00 |
| Our live route (the corridor check's estimate) | about 5,400 | 1.51, over 1.5 by about 40 m |
| Council concept | not known: the concept's park and path steps are not matched yet, and its named streets alone do not join; the row prints it | must be at most 5,940 (ours plus 10%) to be followed |

The limit is 1.5 x 3,572 = 5,358 m. Our route is over it, so the pass looks for a calm route of 5,358 m or less; with none, a calm route up to 2.0 x 3,572 = 7,144 m, printing both lengths. Bexley North to Kogarah: shortest ride 4,079 m.

### Decisions that are the owner's

The detour limit of 1.5 (the owner chose the comparison and the number; it is the project's assumption, not research) and the licence of the agenda map, which is not confirmed. The owner settled "equally well" as at most 10% longer.

## 14. Basis

Steinacker, Meirelles, Freitas and others, "Bicycle network design", Nature Computational Science, 2022 (https://www.nature.com/articles/s43588-022-00318-w). Cost rates: `references/cost-rates.yaml` (Infrastructure Victoria, 2025). Teschke et al., PMC3519333 (2012); Harris et al., PMC3786647 (2013); Mekuria, Furth and Nixon, Low-Stress Bicycling and Network Connectivity (Mineta Transportation Institute, 2012). Measurements: the 33 live map pages of 1 January 2027 and the Camden snapshot of 22 October 2026.
