"""Live duplicate decisions on fixed synthetic development predictions."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import app
from dedup import check_duplicates


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true", required=True)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    cases = {}
    for suite in ("cases", "expanded"):
        for case in json.loads((ROOT / "evals" / (suite + ".json")).read_text(encoding="utf8")):
            cases[case["id"]] = case["transcript"]
    config = json.loads((args.folder / "config.json").read_text(encoding="utf8"))
    if not config.get("routing_trial") or any(cases.get(c["id"]) != c["transcript"] for c in config["cases"]):
        raise SystemExit("Use an original synthetic routing trial.")
    dest = ROOT / "runs" / datetime.now(timezone.utc).strftime("dedup-%Y%m%dT%H%M%SZ")
    dest.mkdir(parents=True)
    print(dest, flush=True)
    key = os.environ["OPENAI_API_KEY"]

    def run(path):
        name = path.stem.split("-", 1)[1]
        row = json.loads(path.read_text(encoding="utf8"))["proposed"]
        start = perf_counter()
        result = check_duplicates(deepcopy(row["before"]), cases[name], key, app.structured_request)
        entry = dict(seconds=perf_counter()-start, baseline=row["after"], agent=result)
        (dest/path.name).write_text(json.dumps(entry, indent=2),encoding="utf8")
        return path.stem, result["deduplication"]

    with ThreadPoolExecutor(max_workers=3) as pool:
        for name, info in pool.map(run, sorted(args.folder.glob("[0-9]*-*.json"))):
            print(name, info["status"], info["removed"], info["flagged_groups"], flush=True)


if __name__ == "__main__":
    main()
