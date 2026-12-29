import json
import re
import sys
from pathlib import Path

from bikeplan.school_list import REFERENCES, real_schools

snapshot, report = Path(sys.argv[1]), Path(sys.argv[2])
elements = json.loads((snapshot / "places.json").read_text())["elements"]
mapped = [e for e in elements if e.get("tags", {}).get("amenity") == "school"]
kept = real_schools(elements, REFERENCES / "nsw-schools.csv")
real = [e for e in kept if e.get("tags", {}).get("amenity") == "school"]
shown = [
    p for p in json.loads((report / "map.json").read_text())["places"] if p["kind"] == "school"
]
named = [p["name"] for p in shown]
words = re.compile(r"pre-?school|kindergarten|university|child ?care", re.I)
print(
    json.dumps(
        {
            "mapped_schools": len(mapped),
            "real_schools": len(real),
            "map_schools": len(shown),
            "unnamed_on_map": sum(1 for n in named if not n),
            "preschool_or_university_names_on_map": sum(1 for n in named if words.search(n)),
        },
        indent=2,
    )
)
