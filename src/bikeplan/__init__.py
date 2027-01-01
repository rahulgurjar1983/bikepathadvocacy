import argparse
import sys
from importlib.metadata import version

from bikeplan.access import write_access
from bikeplan.checks import pages_command, write_checks
from bikeplan.config import ConfigError, config_hash, load_profile, load_region
from bikeplan.fit import fit_summary
from bikeplan.network import build, summarise
from bikeplan.page import profile_rows
from bikeplan.proposal_inputs import load_proposal_inputs
from bikeplan.propose import write_propose
from bikeplan.region_new import NOMINATIM_ENDPOINT, RegionNewError, describe, search, write_region
from bikeplan.review import ClaimError, write_route_figures
from bikeplan.review_claims import write_verdicts
from bikeplan.review_clip import clip_source
from bikeplan.review_measures import write_route_measures
from bikeplan.review_page import write_page
from bikeplan.review_report import write_review
from bikeplan.review_source import capture_source
from bikeplan.route import RouteError, write_corridor
from bikeplan.run import run_all, write_report
from bikeplan.shots import write_shots
from bikeplan.snapshot import (
    OVERPASS_ENDPOINT,
    OverpassError,
    fetch_snapshot,
    publish_snapshot,
    pull_snapshot,
    verify_snapshot,
)
from bikeplan.snapshot_set import publish_missing
from bikeplan.stress import write_stress
from bikeplan.verify import verify_outputs
from bikeplan.width import width_summary

LEAVES = {
    "access": "Score access to destinations",
    "propose": "Propose bike path projects",
    "run": "Run the full pipeline for a region",
    "verify": "Verify the outputs of a run",
}

STRESS_HELP = "Score the stress level of each road edge"
REPORT_HELP = "Build the public report and its data files"
REVIEW_HELP = "Review a route and build its report"
CHECKS_HELP = "Build checks.html from a test run and the specs"
SHOTS_HELP = "Take phone and desktop pictures of a report page"

GROUPS = {
    "config": {"show": "Show the resolved config"},
    "network": {"summary": "Summarise the road network"},
    "width": {"summary": "Summarise road widths"},
    "fit": {"summary": "Summarise cycleway fit"},
    "region": {
        "corridor": "Make a region from a route file",
        "new": "Make a region file for a council or city",
    },
    "route": {
        "figures": "Measure a route: facilities, stress levels, breaks, crossings, flags",
        "clip": "Clip the lines of a saved plan source to a boundary",
        "measures": "Measure a plan's paths, streets, people reached and schools near",
        "verdicts": "Judge the claims of a plan from its saved measures",
        "page": "Write the private review page from saved verdicts",
    },
    "snapshot": {
        "review-source": "Save a plan source and its credit in private storage",
        "fetch": "Fetch the input data of a region",
        "verify": "Check a snapshot folder against its manifest",
        "publish": "Upload a snapshot to its release and copy its manifest",
        "pull": "Download a snapshot from its release and verify it",
        "set": "Fetch, check and publish the snapshot of each council in a set not yet published",
    },
}

GROUP_HELP = {
    "config": "Config commands",
    "network": "Network commands",
    "width": "Width commands",
    "fit": "Fit commands",
    "region": "Region commands",
    "route": "Route commands",
    "snapshot": "Snapshot commands",
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="bikeplan")
    parser.add_argument("--version", action="version", version=f"bikeplan {version('bikeplan')}")
    commands = parser.add_subparsers(dest="command", metavar="COMMAND", required=True)
    for name, text in LEAVES.items():
        if name in {"access", "propose", "run"}:
            continue
        leaf = commands.add_parser(name, help=text, description=text)
        if name == "verify":
            leaf.add_argument("directory", help="Output folder of a run")
            leaf.add_argument(
                "--full", action="store_true", help="Also recompute the community results"
            )
            leaf.add_argument("--region", help="Region file, to recompute from inputs")
            leaf.add_argument("--snapshot", help="Snapshot folder, to recompute from inputs")
    stress = commands.add_parser("stress", help=STRESS_HELP, description=STRESS_HELP)
    stress.add_argument("region", help="Region file")
    stress.add_argument("--snapshot", required=True, help="Snapshot folder")
    stress.add_argument("--out", required=True, help="Output directory")
    access = commands.add_parser("access", help=LEAVES["access"], description=LEAVES["access"])
    access.add_argument("region", help="Region file")
    access.add_argument("--snapshot", required=True, help="Snapshot folder")
    access.add_argument("--out", required=True, help="Output directory")
    access.add_argument("--assumptions", action="store_true", help="Include assumed all-ages links")
    propose = commands.add_parser("propose", help=LEAVES["propose"], description=LEAVES["propose"])
    propose.add_argument("region", help="Region file")
    propose.add_argument("--snapshot", required=True, help="Snapshot folder")
    propose.add_argument("--out", required=True, help="Output directory")
    propose.add_argument("--proposal-inputs", help="Public sourced proposal metadata file")
    run = commands.add_parser("run", help=LEAVES["run"], description=LEAVES["run"])
    run.add_argument("region", help="Region file")
    run.add_argument("--snapshot", required=True, help="Snapshot folder")
    run.add_argument("--out", required=True, help="Output directory")
    run.add_argument("--proposal-inputs", help="Public sourced proposal metadata file")
    run.add_argument("--cache-dir", help="Folder for the reusable graph")
    run.add_argument("--log", help="File for the time, memory and cache record")
    report = commands.add_parser("report", help=REPORT_HELP, description=REPORT_HELP)
    report.add_argument("region", help="Region file")
    report.add_argument("--snapshot", required=True, help="Snapshot folder")
    report.add_argument("--out", required=True, help="Output directory")
    report.add_argument("--proposal-inputs", help="Public sourced proposal metadata file")
    report.add_argument("--cache-dir", help="Folder for the reusable graph")
    report.add_argument("--log", help="File for the time, memory and cache record")
    review = commands.add_parser("review", help=REVIEW_HELP, description=REVIEW_HELP)
    review.add_argument("route", help="Route file")
    review.add_argument("--claims", required=True, help="Claims file")
    review.add_argument("--region", required=True, help="Region file")
    review.add_argument("--snapshot", required=True, help="Snapshot folder")
    review.add_argument("--out", required=True, help="Output directory")
    review.add_argument("--reply", help="Right of reply file")
    checks = commands.add_parser("checks", help=CHECKS_HELP, description=CHECKS_HELP)
    checks.add_argument("junit", nargs="?", help="Test results in JUnit XML")
    checks.add_argument("--root", default=".", help="Repository folder")
    checks.add_argument("--out", help="Output file")
    checks.add_argument("--release", help="Folder holding the release reports")
    checks.add_argument("--pages", help="Folder of reports to measure against the page rules")
    shots = commands.add_parser("shots", help=SHOTS_HELP, description=SHOTS_HELP)
    shots.add_argument("page", help="Report page")
    shots.add_argument("--out", required=True, help="Output folder")
    for name, subs in GROUPS.items():
        group = commands.add_parser(name, help=GROUP_HELP[name], description=GROUP_HELP[name])
        group_commands = group.add_subparsers(
            dest="subcommand", metavar="SUBCOMMAND", required=True
        )
        for sub, text in subs.items():
            leaf = group_commands.add_parser(
                sub, help=text, description=text, prog=f"bikeplan {name} {sub}"
            )
            if (name, sub) == ("config", "show"):
                leaf.add_argument("region", help="Region file")
            if (name, sub) in {("network", "summary"), ("width", "summary"), ("fit", "summary")}:
                leaf.add_argument("region", help="Region file")
                leaf.add_argument("--snapshot", required=True, help="Snapshot folder")
            if (name, sub) == ("region", "corridor"):
                leaf.add_argument("route", help="Route file")
                leaf.add_argument("--id", required=True, help="Region ID")
                leaf.add_argument("--like", required=True, help="Region file to copy")
                leaf.add_argument("--out", default="regions", help="Output directory")
            if (name, sub) == ("region", "new"):
                leaf.add_argument("place", help="Place name to search for")
                leaf.add_argument("--pick", type=int, help="Number of the match to write")
                leaf.add_argument("--id", help="Region ID")
                leaf.add_argument("--like", help="Region file whose settings to copy")
                leaf.add_argument("--out", default="regions", help="Output directory")
                leaf.add_argument("--endpoint", default=NOMINATIM_ENDPOINT, help="Search endpoint")
            if (name, sub) == ("route", "figures"):
                leaf.add_argument("route", help="Route file")
                leaf.add_argument("--region", required=True, help="Region file")
                leaf.add_argument("--snapshot", required=True, help="Snapshot folder")
                leaf.add_argument("--out", required=True, help="Output directory")
                leaf.add_argument("--claims", help="Claims file, for verdicts")
            if (name, sub) == ("route", "measures"):
                leaf.add_argument("route", help="Route file")
                leaf.add_argument("--region", required=True, help="Region file")
                leaf.add_argument("--snapshot", required=True, help="Snapshot folder")
                leaf.add_argument("--out", required=True, help="Output directory")
            if (name, sub) == ("route", "verdicts"):
                leaf.add_argument("measures", help="measures.json of the plan")
                leaf.add_argument("--layers", required=True, help="layers.json of the clip")
                leaf.add_argument("--source", required=True, help="Saved plan source file")
                leaf.add_argument("--claims", required=True, help="Claims file")
                leaf.add_argument("--reply", required=True, help="Right of reply file")
                leaf.add_argument("--out", required=True, help="New folder under data/private")
            if (name, sub) == ("route", "page"):
                leaf.add_argument("folder", help="Verdicts folder of the plan")
                leaf.add_argument("--source-manifest", required=True, help="source-manifest.json")
                leaf.add_argument("--reply", required=True, help="Right of reply file")
                leaf.add_argument("--lines", help="lines.geojson of the clip, for the map")
                leaf.add_argument("--out", required=True, help="New folder under data/private")
            if (name, sub) == ("route", "clip"):
                leaf.add_argument("folder", help="Saved plan source folder")
                leaf.add_argument("--boundary", required=True, help="Boundary GeoJSON file")
                leaf.add_argument("--out", required=True, help="New folder under data/private")
            if (name, sub) == ("snapshot", "review-source"):
                leaf.add_argument("url", help="Public source URL")
                leaf.add_argument("--out", required=True, help="New folder under data/private")
                leaf.add_argument("--licence", required=True, help="Source licence")
                leaf.add_argument("--credit", required=True, help="Credit asked for by the source")
            if (name, sub) == ("snapshot", "fetch"):
                leaf.add_argument("region", help="Region file")
                leaf.add_argument("--out", required=True, help="Output directory")
                leaf.add_argument("--endpoint", default=OVERPASS_ENDPOINT, help="Overpass endpoint")
            if (name, sub) in {("snapshot", "verify"), ("snapshot", "publish")}:
                leaf.add_argument("directory", help="Snapshot folder")
            if (name, sub) == ("snapshot", "verify"):
                leaf.add_argument("--region", help="Region file that names the required adapters")
            if (name, sub) == ("snapshot", "set"):
                leaf.add_argument("set_file", help="Set file")
                leaf.add_argument("--root", default=".", help="Repository folder")
                leaf.add_argument("--cache", default="data/cache", help="Folder for fetched files")
                leaf.add_argument("--only", action="append", help="Council id to run, repeatable")
                leaf.add_argument("--seconds", type=float, help="Time limit for each council")
            if (name, sub) == ("snapshot", "pull"):
                leaf.add_argument("manifest", help="Manifest file")
    return parser


def profile_lines(item):
    for name, value, source, assumed in profile_rows(item):
        mark = " [assumption]" if assumed else ""
        yield f"  {name} {value} ({source}){mark}"


def config_show(path: str) -> int:
    try:
        region = load_region(path)
        profile = load_profile(region.profile)
    except ConfigError as error:
        print(error, file=sys.stderr)
        return 1
    print(f"region: {region.id} ({region.name})")
    print(f"country: {region.country} {region.subdivision}")
    print(f"profile: {profile.id} ({profile.name})")
    print("values:")
    for line in profile_lines(profile):
        print(line)
    print(f"config_hash: {config_hash(region, profile)}")
    return 0


def network_summary(path: str, snapshot: str) -> int:
    try:
        region = load_region(path)
        graph = build(snapshot, region, load_profile(region.profile))
    except (ConfigError, OSError) as error:
        print(error, file=sys.stderr)
        return 1
    figures = summarise(graph)
    print(f"edges {figures['edges']}")
    print(f"bike_km {figures['bike_km']:.3f}")
    for key in ("speed", "lanes", "parking"):
        print(f"{key}_tag_share {figures[f'{key}_tag_share']:.3f}")
    return 0


def width_summary_command(path: str, snapshot: str) -> int:
    try:
        region = load_region(path)
        profile = load_profile(region.profile)
        km = width_summary(build(snapshot, region, profile), profile)
    except (ConfigError, OSError) as error:
        print(error, file=sys.stderr)
        return 1
    for (source, confidence), value in sorted(km.items()):
        print(f"{source} {confidence} {value:.3f}")
    return 0


def fit_summary_command(path: str, snapshot: str) -> int:
    try:
        region = load_region(path)
        profile = load_profile(region.profile)
        found = fit_summary(
            build(snapshot, region, profile), profile, region.proposals.disruption_weights
        )
    except (ConfigError, OSError) as error:
        print(error, file=sys.stderr)
        return 1
    for fix, km in found["km_by_fix"].items():
        print(f"{fix}_km {km:.3f}")
    print(f"no_fit_km {found['no_fit_km']:.3f}")
    print(f"robust_share {found['robust_share']:.3f}")
    for kind, count in found["junctions"].items():
        print(f"junction_{kind} {count}")
    return 0


def stress(path: str, snapshot: str, out: str) -> int:
    try:
        region = load_region(path)
        profile = load_profile(region.profile)
        summary = write_stress(build(snapshot, region, profile), profile, out)
    except (ConfigError, OSError) as error:
        print(error, file=sys.stderr)
        return 1
    for lts, km in summary["km_by_lts"].items():
        print(f"lts{lts}_km {km:.3f}")
    print(f"aaa_km {summary['km_aaa']:.3f}")
    return 0


def access(path: str, snapshot: str, out: str, assumptions: bool = False) -> int:
    try:
        region = load_region(path)
        profile = load_profile(region.profile)
        summary = write_access(
            build(snapshot, region, profile), region, profile, snapshot, out, assumptions
        )
    except (ConfigError, OSError) as error:
        print(error, file=sys.stderr)
        return 1
    print(f"safety_scenario {summary['safety_scenario']}")
    print(f"access_score {summary['score']}")
    for kind, people in summary["safe_people"].items():
        print(f"{kind}_safe_people {people:.0f}")
    return 0


def propose(path: str, snapshot: str, out: str, proposal_inputs=None) -> int:
    try:
        region = load_region(path)
        profile = load_profile(region.profile)
        metadata = load_proposal_inputs(proposal_inputs)
        records = write_propose(
            build(snapshot, region, profile),
            region,
            profile,
            snapshot,
            out,
            proposal_inputs=metadata,
        )
    except (ConfigError, OSError) as error:
        print(error, file=sys.stderr)
        return 1
    print(f"projects {len(records)}")
    if records:
        print(f"score_after {records[-1]['score_after']}")
    return 0


def run(path: str, snapshot: str, out: str, proposal_inputs=None, cache=None, log=None) -> int:
    try:
        region = load_region(path)
        summary = run_all(
            region, load_profile(region.profile), snapshot, out, proposal_inputs, cache, log
        )
    except (ConfigError, OSError) as error:
        print(error, file=sys.stderr)
        return 1
    print(f"score_before {summary['score']['before']}")
    print(f"score_after {summary['score']['after']}")
    print(f"projects {summary['projects']}")
    return 0


def verify(
    directory: str, full: bool = False, region: str | None = None, snapshot: str | None = None
) -> int:
    if (region is None) != (snapshot is None) or (region and not full):
        print("fail inputs: --region and --snapshot go together with --full", file=sys.stderr)
        return 1
    try:
        results = verify_outputs(directory, full, region, snapshot)
    except (OSError, ValueError, KeyError) as error:
        print(f"fail inputs: {error!r}", file=sys.stderr)
        return 1
    failed = 0
    if full and region is None:
        print("structural only: no region and snapshot, so nothing was recomputed")
    for name, problems in results:
        if problems:
            failed += 1
            print(f"fail {name}: {'; '.join(problems)}", file=sys.stderr)
        else:
            print(f"ok {name}")
    return 1 if failed else 0


def report(path: str, snapshot: str, out: str, proposal_inputs=None, cache=None, log=None) -> int:
    try:
        region = load_region(path)
        profile = load_profile(region.profile)
        figures = write_report(region, profile, snapshot, out, proposal_inputs, cache, log)
    except (ConfigError, OSError) as error:
        print(error, file=sys.stderr)
        return 1
    for item in figures:
        print(f"{item['id']} {item['value']} {item['unit']}")
    return 0


def review(route: str, claims: str, region: str, snapshot: str, out: str, reply=None) -> int:
    try:
        write_review(route, claims, load_region(region), snapshot, out, reply)
    except (ClaimError, ConfigError, OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1
    print(out)
    return 0


def region_corridor(route: str, region_id: str, like: str, out: str) -> int:
    try:
        target = write_corridor(route, region_id, like, out)
    except (RouteError, ConfigError, OSError) as error:
        print(error, file=sys.stderr)
        return 1
    print(target)
    return 0


def region_new_command(place: str, pick, region_id, like, out: str, endpoint: str) -> int:
    try:
        matches = search(place, endpoint)
        if pick is None:
            for number, item in enumerate(matches, 1):
                print(describe(number, item))
            return 0
        if not 1 <= pick <= len(matches):
            raise RegionNewError(f"pick {pick} is not one of the {len(matches)} matches")
        target = write_region(matches[pick - 1], out, region_id, like)
    except (RegionNewError, OSError) as error:
        print(error, file=sys.stderr)
        return 1
    print(target)
    return 0


def route_figures_command(route: str, region: str, snapshot: str, out: str, claims) -> int:
    try:
        target = write_route_figures(route, load_region(region), snapshot, out, claims)
    except (RouteError, ClaimError, ConfigError, OSError) as error:
        print(error, file=sys.stderr)
        return 1
    print(target)
    return 0


def snapshot_fetch(path: str, out: str, endpoint: str) -> int:
    try:
        manifest = fetch_snapshot(load_region(path), out, endpoint)
    except (ConfigError, OverpassError, OSError) as error:
        print(error, file=sys.stderr)
        return 1
    for entry in manifest["files"]:
        print(f"{entry['name']} {entry['sha256']} {entry['bytes']}")
    return 0


def snapshot_verify(directory: str, region: str | None = None) -> int:
    try:
        adapters = load_region(region).snapshot.adapters if region else None
        passed, failed = verify_snapshot(directory, adapters)
    except (ConfigError, OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1
    for line in passed:
        print(line)
    for line in failed:
        print(line, file=sys.stderr)
    return 1 if failed else 0


def snapshot_publish(directory: str) -> int:
    code = snapshot_verify(directory)
    if code:
        return code
    try:
        publish_snapshot(directory)
    except OSError as error:
        print(error, file=sys.stderr)
        return 1
    return 0


def snapshot_set_command(
    set_file: str, root: str, cache: str, only: list[str] | None, seconds: float | None
) -> int:
    try:
        failed = publish_missing(set_file, root, cache, only, seconds)
    except (ConfigError, OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1
    return 1 if failed else 0


def snapshot_pull(manifest: str) -> int:
    try:
        target = pull_snapshot(manifest)
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1
    return snapshot_verify(str(target))


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "stress":
        return stress(args.region, args.snapshot, args.out)
    if args.command == "access":
        return access(args.region, args.snapshot, args.out, args.assumptions)
    if args.command == "propose":
        return propose(args.region, args.snapshot, args.out, args.proposal_inputs)
    if args.command == "run":
        return run(
            args.region, args.snapshot, args.out, args.proposal_inputs, args.cache_dir, args.log
        )
    if args.command == "verify":
        return verify(args.directory, args.full, args.region, args.snapshot)
    if args.command == "report":
        return report(
            args.region, args.snapshot, args.out, args.proposal_inputs, args.cache_dir, args.log
        )
    if args.command == "review":
        return review(args.route, args.claims, args.region, args.snapshot, args.out, args.reply)
    if args.command == "shots":
        return write_shots(args.page, args.out)
    if args.command == "checks" and args.pages:
        return pages_command(args.pages, args.root)
    if args.command == "checks":
        if not (args.junit and args.out and args.release):
            print("checks needs junit, --out and --release, or --pages", file=sys.stderr)
            return 2
        return write_checks(args.root, args.junit, args.out, args.release)
    if (args.command, getattr(args, "subcommand", None)) == ("config", "show"):
        return config_show(args.region)
    if (args.command, getattr(args, "subcommand", None)) == ("width", "summary"):
        return width_summary_command(args.region, args.snapshot)
    if (args.command, getattr(args, "subcommand", None)) == ("fit", "summary"):
        return fit_summary_command(args.region, args.snapshot)
    if (args.command, getattr(args, "subcommand", None)) == ("network", "summary"):
        return network_summary(args.region, args.snapshot)
    if (args.command, getattr(args, "subcommand", None)) == ("region", "corridor"):
        return region_corridor(args.route, args.id, args.like, args.out)
    if (args.command, getattr(args, "subcommand", None)) == ("region", "new"):
        return region_new_command(
            args.place, args.pick, args.id, args.like, args.out, args.endpoint
        )
    if (args.command, getattr(args, "subcommand", None)) == ("route", "figures"):
        return route_figures_command(args.route, args.region, args.snapshot, args.out, args.claims)
    if (args.command, getattr(args, "subcommand", None)) == ("route", "measures"):
        try:
            print(
                write_route_measures(args.route, load_region(args.region), args.snapshot, args.out)
            )
        except (RouteError, ConfigError, OSError) as error:
            print(error, file=sys.stderr)
            return 1
        return 0
    if (args.command, getattr(args, "subcommand", None)) == ("route", "verdicts"):
        try:
            print(
                write_verdicts(
                    args.measures, args.layers, args.source, args.claims, args.reply, args.out
                )
            )
        except (ConfigError, ClaimError, OSError, ValueError, KeyError) as error:
            print(error, file=sys.stderr)
            return 1
        return 0
    if (args.command, getattr(args, "subcommand", None)) == ("route", "page"):
        try:
            print(write_page(args.folder, args.source_manifest, args.reply, args.out, args.lines))
        except (ConfigError, OSError, ValueError, KeyError) as error:
            print(error, file=sys.stderr)
            return 1
        return 0
    if (args.command, getattr(args, "subcommand", None)) == ("route", "clip"):
        try:
            print(clip_source(args.folder, args.boundary, args.out))
        except (ConfigError, OSError, ValueError) as error:
            print(error, file=sys.stderr)
            return 1
        return 0
    if (args.command, getattr(args, "subcommand", None)) == ("snapshot", "review-source"):
        try:
            print(capture_source(args.url, args.out, args.licence, args.credit))
        except (ConfigError, OSError, OverpassError, ValueError) as error:
            print(error, file=sys.stderr)
            return 1
        return 0
    if (args.command, getattr(args, "subcommand", None)) == ("snapshot", "fetch"):
        return snapshot_fetch(args.region, args.out, args.endpoint)
    if (args.command, getattr(args, "subcommand", None)) == ("snapshot", "verify"):
        return snapshot_verify(args.directory, args.region)
    if (args.command, getattr(args, "subcommand", None)) == ("snapshot", "publish"):
        return snapshot_publish(args.directory)
    if (args.command, getattr(args, "subcommand", None)) == ("snapshot", "set"):
        return snapshot_set_command(args.set_file, args.root, args.cache, args.only, args.seconds)
    if (args.command, getattr(args, "subcommand", None)) == ("snapshot", "pull"):
        return snapshot_pull(args.manifest)
    return 0
