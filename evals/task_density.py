"""Offline plan and summaries. Reference labels never enter the application."""
import argparse
import csv
from pathlib import Path
import sys

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from density import measure


def comparison(tokens, expected, extracted):
    row = {"input_tokens": tokens}
    for label, count in (("expected", expected), ("extracted", extracted)):
        for name, value in measure(tokens, count).items():
            row[f"{label}_{name}"] = value
    return row


def summarize_density(rows, cases):
    labels = {case["id"]: len(case["expected_actions"]) for case in cases
              if isinstance(case.get("expected_actions"), list)}
    result = {}
    for tier in ("standard", "extended", "all"):
        observed = [(r, r["output"]["density"]) for r in rows if r["output"].get("density")
                    and (tier == "all" or r["output"]["density"]["segment"] == tier)]
        paired = [(d["input_tokens"], labels[r["case"]], len(r["output"]["actions"]))
                  for r, d in observed if r["status"] == 200 and r.get("case") in labels]
        result[tier] = dict(observed=len(observed), paired=len(paired),
                            failed=sum(r["status"] != 200 for r, _ in observed),
                            pooled=comparison(*map(sum, zip(*paired))) if paired else None)
    result["missing_telemetry"] = len(rows) - result["all"]["observed"]
    return result


# Fixed assignments in ascending task order (3, 10, 25, 50).
# Only feasible planning cells (at least 20 tokens/task) are included.
COMPLEXITY = {"L": "low", "M": "medium", "H": "high"}
PLACEMENT = {"U": "uniform", "B": "beginning-heavy", "M": "middle-heavy",
             "E": "end-heavy", "V": "U-shaped"}
DESIGN = {
    100: "LU",
    200: "MU LB",
    500: "HU MM LV",
    1000: "HE HV MU LM",
    1500: "MV HM MB LE",
    2500: "HB LE LM MV",
    3500: "MB ME HM LU",
    4500: "LV HB HE MM",
    5000: "MM LB HU MV",
    10000: "LM ME MB HU",
    20000: "LB HV MU HE",
    30000: "HM HU LV ME",
    40000: "ME LM HV LU",
    50000: "HV MU LE LB",
    100000: "HE LV MB MM",
    200000: "LU MV HM HB",
    350000: "LM MU LE HB",
}


def plan():
    for n, assignments in DESIGN.items():
        volumes = [k for k in (3, 10, 25, 50) if n >= 20 * k]
        for k, (level, pattern) in zip(volumes, assignments.split(), strict=True):
            yield dict(source="planned", segment="standard" if n < 5000 else "extended",
                       complexity=COMPLEXITY[level], distribution=PLACEMENT[pattern],
                       status=None, **comparison(n, k, None))


def historical(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            status = int(row["status"])
            yield dict(source="historical", segment="original", status=status,
                       **comparison(int(row["tokens"]), int(row["expected"]),
                                    int(row["cards"]) if status == 200 else None))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--historical", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    rows = list(historical(args.historical) if args.historical else plan())
    with args.output.open("x", encoding="utf8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    print(len(rows), "rows")
