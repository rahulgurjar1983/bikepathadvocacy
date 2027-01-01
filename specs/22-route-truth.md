# Spec 22: Route truth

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
| FR-22.9 | Existing path first. A link with no work costs no work metres, so a usable path beats a road that needs works unless the path is longer than the road by more than the work and crossing metres. After the tree is built, each work of 150 m or more with 70% of its length within 30 m of a usable path is either dropped (the path serves the same trips within 25% more distance) or kept with a printed reason: `path_unusable` (unpaved, narrow, cut off), `other_side` (the road has 3 or more lanes and the path is more than 12 m away), `serves_places` (a place is reached only by the road) or `no_detour` (the path needs more than 25% extra distance). The audit lists every such work with its reason. | MUST |
| FR-22.10 | Large sites. A place with a site takes every entry as a candidate, plus confirmed entrances. The tree joins the candidate with the lowest added effective length, with ties broken by node ID. A place with no site keeps the single nearest node, as now. | MUST |
| FR-22.11 | Gates and owners. A closed gate is never an entry and never part of a route. An unknown gate is an entry only when no open one serves the site, and the report says "gate status unknown" for that place. The tool draws no new path over a way with `access` of `private` or `no`, over `informal=yes`, or over a site's own polygon. It flags an existing route over a closed or unknown gate. It never states a right of way or an owner's consent that no source gives. | MUST |
| FR-22.12 | Remote places. A place is left out when its shortest bike-legal route to the nearest other joined place is longer than `max_trip_km`. A ferry wharf with no bike-legal road or path to the main network is left out, and so is any place reached only through a national park, nature reserve or protected area. An outside route (FR-17.1) never crosses such an area. `place_type` is unchanged; the leaving out happens when places join. | MUST |
| FR-22.13 | Say so. The coverage section lists the places left out, by reason and count, with names, and lists the places joined through an unknown gate. The number of left-out places is a figure with a command. | MUST |
| FR-22.14 | Before and after. `bikeplan compare` writes `compare.csv` for all 33 councils: routes km, cost, parking spaces, schools reached, trips, all-ages share, spots, and works beside a path, each before and after. Regression guard: no council loses a school that had a route, unless `left_out.json` names that school with a reason from FR-22.12 or FR-22.11. The guard fails hard. | MUST |

## 5. Acceptance cases and worked cases

| Case | Rule | Worked by hand |
|------|------|----------------|
| A1 | FR-22.8 | Camden. Direct path 1,470 m, stress factor 1, Corridors first factor 0.5: 735 m. Gregory Hills Drive route 1,496 m: 748 m, plus four signal spots at 1,667 m each: 6,667 m. Total 7,415 m. The Drive branch stays in the tree only if it saves more than 7,415 − 735 = 6,680 m elsewhere. Expect: the plan follows the direct path up to the college junction, and no work lies along it. |
| A2 | FR-22.9 | Road diet 1.64 km (Hoxton Park Road): work metres 1.64 × 1,667 = 2,733 m, effective 1,640 + 2,733 = 4,373 m. A usable path of 2.0 km beside it costs 2,000 m. The path wins. Expect: no road diet there, unless a reason is printed. |
| A3 | FR-22.9 | Same road, path 5.0 km long (detour 205%, over 25%): reason `no_detour`, the work stays and the audit names it. |
| A4 | FR-22.10 | A college with three entries whose added lengths are 900 m, 1,400 m and 1,100 m joins the 900 m one. With no site polygon, the nearest node is used (old behaviour). |
| A5 | FR-22.11 | Node 6127473336 (`locked=yes`) is never an entry. The route to St Gregory's College ends at the open or unknown entry on the path side, and the report says "gate status unknown at the college gate". The way 1297290990 gets no new-path work. |
| A6 | FR-22.12 | A wharf whose nearest road node is 2.1 km away across bush, with `max_trip_km` of 5 and the nearest place 6.3 km by bike-legal route, is left out with "more than 5 km from any other place". Northern Beaches: The Basin Wharf, Mackerel Beach Wharf, Lovett Bay and Halls Wharf are left out. |
| A7 | FR-22.7 | Spots at 0 m, 20 m and 40 m along a road: gaps 20 and 20, so one spot. Signals once: $1.5M, not $4.5M. Spots at 0 m and 36 m: two spots. |
| A8 | FR-22.1 | Camden map: layer "All ages today on my pick" shows 51.5 km, and the council figure reads "345.6 km of all-ages streets and paths in Camden". |
| A9 | FR-22.2 | "Northern Beaches’ streets"; "Camden’s streets". |
| A10 | FR-22.3 | Blue Mountains and Ryde: the search box shows a real street name; no page text holds "unnamed". |
| A11 | FR-22.4 | Wollondilly: West Cliff Fire Trail (`highway=track`) leaves "Bike paths today" and lands in "Unsealed tracks". |
| A12 | FR-22.5 | Camden Valley Way cycleway falls from 167 km to the km of its own same-name chains. |
| A13 | FR-22.6 | A change of works 0.3 km and 2.0 km apart (gap over 100 m) is two changes, each with a ride link between its own ends. |
| A14 | FR-22.14 | A run that drops a school with a route and no reason exits 1 naming the school. |
| A15 | map legibility | At council zoom the map shows suburb names and an on-map key. At zoom 15, no spot badge covers more than 30% of a school marker (measured in headless Chromium). |

The toy tests use the fixtures of the old tests, so an old test sees no new cost unless its fixture gives a link a spot or a fix cost.

## 6. Why works lie beside existing paths (fault 2)

Measured on the 33 maps (`/tmp/rt/why.py`, `/tmp/rt/why2.py`), 129 works, 51.7 km:

- By the option the council's pick uses: Main roads with separation 74% (38.2 km, 11 councils), Corridors first 14% (7.0 km, 15 councils), Calm streets 11% (5.9 km), Shortest 1%.
- By geometry: path not on the pick and within 12 m 49.5%; path not on the pick, 12 to 30 m away 34.6%; the path is also on the pick 10.2%; a new path proposed beside an existing one 5.7%.
- By path kind: a trail-like name 13% (6.9 km); a crossing spot nearby 3%; nothing in the map data 84%.

Cause, from `link_weight` in `options.py`: under Main roads with separation a road that can be separated costs its bare length, exactly like an LTS 1 path. A path with any crossing stress (LTS 2 or more) costs 1.2 to 6 times more. So a fixable road beats a path, and build cost is in no weight. Under Corridors first the path gets 0.5, yet the tree still serves each place by the cheapest branch, and crossings cost nothing. Some works are right: a narrow or unpaved path, or the far side of a wide road. FR-22.9 keeps those with a printed reason. What the map data cannot split further (the 84%) the first audit row reports from the real build.

## 7. Method, and why not a home-made one

The tree stays a Steiner tree (networkx, Mehlhorn), the standard method for the cheapest connected network. Steinacker et al. (Nature Computational Science, 2022) show the lowest-budget connected bike network is a spanning tree, and add crossing and turn penalties to the cyclist preference graph. That is what FR-22.8 does. Routing tools such as Valhalla and BRouter price crossings the same way. No source puts crossing penalties inside the Steiner term itself; this spec prices them as edge weights, so the networkx call does not change. Large sites are a group Steiner problem (join one node from a group). It is NP-hard, so FR-22.10 uses the greedy choice above, which is deterministic.

## 8. Figures expected to move

Routes km, cost, parking spaces, schools reached, trips, all-ages share and spots change in every council that has a crossing, a work beside a path or a left-out wharf. Routes shorten where a direct path replaces a road; cost falls where works beside paths go; spots fall by about 200 of 699; parking falls with the works beside paths (2,478 spaces at most). Schools and trips may fall only through FR-22.11 and FR-22.12. Hero tiles and the map label change their words, not their meaning, except the map layer count (345.6 to 51.5 km in Camden). `compare.csv` (FR-22.14) measures every one.

## 9. Old tests that clash

CLAUDE.md: a test is never changed only to make it pass. Where this spec changes page text, the row amends the test narrowly, keeps its name and checks, and names the rule (`Amends: <test> per FR-22.<n>`). Route and figure tests are never amended; they keep passing because new weights only act when a fixture has a spot or a fix cost.

| Test | Treatment |
|------|-----------|
| `test_access_places.py` case `({"amenity": "ferry_terminal"}, "station")` | Stays. `place_type` is unchanged (FR-22.12). |
| `test_network_options.py`: `test_fr17_2_each_option_is_connected_holds_every_place_and_takes_its_own_road`, `test_fr17_2_the_stress_factor_sets_the_calm_weight`, `test_fr17_2_a_link_with_no_fix_costs_the_no_fix_factor_more`, `test_fr17_3_shuffled_input_order_gives_the_same_links` | Stay intact. Fixtures have no cost rows, so work and crossing metres are 0. A failure means the code is wrong. |
| `test_corridors_first.py::test_fr18_6_corridors_first_takes_the_paved_path_where_calm_streets_take_the_road` | Stays intact, same reason. |
| `test_snap_main_part.py`, `test_network_outside.py`, `test_access_homes.py` | Stay. A place with no site keeps the single nearest node. Outside routes change only across protected areas, which the fixtures lack. |
| `test_spots.py::test_fr20_2_*` | Stay. Amend narrowly only if a fixture holds two spots within 35 m. |
| `test_paths_today.py::test_fr21_1_ways_with_one_name_and_the_unnamed_way_they_touch_form_one_item`, `test_fr21_1_a_footway_is_a_path_only_when_bikes_are_designated`, and any case using `highway=track` | Amend narrowly per FR-22.4 and FR-22.5 only if the fixture's unnamed way exceeds 300 m or uses `track`. |
| `test_map_page.py::test_fr21_3_street_changes_join_the_works_of_one_street_fix_and_stage` | Stays if its two lines lie within 100 m; else amend per FR-22.6. |
| `test_wording_safe.py::test_fr21_9_the_search_example_is_a_street_change_and_lists_a_result` | Stays; FR-22.3 only adds to it. |
| `test_page_five_minutes.py::test_fr20_1_the_stage_km_start_from_the_modelled_km_and_add_each_stage_gain`, `test_fr20_1_every_stage_tile_on_the_grid_page_shows_the_modelled_km` | Stay intact. `stages.*.km` and the tile value do not change; only the label words do. |
| `test_checks_audit.py::test_fr17_15_an_unnamed_street_in_the_ask_fails` | Stays. The data key keeps "unnamed"; FR-22.3 acts on the visible text. |

## 10. Loop work

Rows W2.1 to W2.8 in `PROGRESS.md`, in order. Each proves its claim on Camden and on two councils of a different kind: a coastal and water one (Northern Beaches, with wharves and bush), a bush one (Blue Mountains) or a dense inner one (Inner West). Real builds run on GitHub.

## 11. Basis

Steinacker, Meirelles, Freitas and others, "Bicycle network design", Nature Computational Science, 2022 (https://www.nature.com/articles/s43588-022-00318-w). Cost rates: `references/cost-rates.yaml` (Infrastructure Victoria, 2025). Measurements: the 33 live map pages of 1 January 2027 and the Camden snapshot of 22 October 2026.
