"""Post-inference scoring only. Each action can earn credit at most once."""
import re
from statistics import mean


def ratio(x, y):
    return x / y if y else None


def words(s):
    return re.findall("[a-z]+", (s or "").lower())


def match(ref, action):
    tokens = words(action.get("task"))
    if set(tokens) & {"never", "not", "cancel", "cancelled"}:
        return False
    required = set(words(ref["task"])) - {"and"}
    actual = set(tokens)
    for v in ("check", "review", "file", "verify", "update", "archive", "inspect", "approve"):
        if v.rstrip("e")+"ing" in tokens or (v == "verify" and "verifying" in tokens):
            actual.add(v)
    return required <= actual


def score(case, row):
    refs = case["expected_actions"]
    ok = row["status"] == 200
    actions = row["output"]["actions"] if ok else []
    matches, duplicate = {}, 0
    for action in actions:
        candidates = [i for i, ref in enumerate(refs) if match(ref, action)]
        if len(candidates) == 1:
            i = candidates[0]
            if i in matches:
                duplicate += 1
            else:
                matches[i] = action

    def fields(indices):
        found = [i for i in indices if i in matches]
        n = len(found)
        owners = sum(words(matches[i].get("owner")) == words(refs[i]["owner"]) for i in found)
        dates = sum(" ".join(words(matches[i].get("deadline"))).removeprefix("by ") ==
                    refs[i]["deadline"].lower() for i in found)
        return dict(expected=len(indices), tp=n, fn=len(indices)-n,
                    recall=ratio(n,len(indices)) if ok else None,
                    owner_accuracy=ratio(owners,n), deadline_accuracy=ratio(dates,n),
                    reviewed=sum(bool(matches[i].get("needs_review")) for i in found),
                    predicted=sum(bool(matches[i].get("predictions")) for i in found))

    positions = [fields([i for i,r in enumerate(refs) if r["segment"] == j]) for j in range(1,6)]
    recalls = [p["recall"] for p in positions if p["recall"] is not None]
    a,b,c = [positions[q]["recall"] for q in (0,2,4)]
    gap = None if None in (a,b,c) else 100*((a+c)/2-b)
    tp = len(matches)
    return dict(**fields(range(len(refs))), completed=ok, fp=len(actions)-tp,
                precision=ratio(tp,len(actions)), f1=ratio(2*tp,len(actions)+len(refs)) if ok else None,
                duplicates=duplicate, cards=len(actions) if ok else None,
                human_review=ratio(sum(bool(x.get("needs_review")) for x in actions),len(actions)),
                positions=positions, middle_gap_pp=gap, worst_recall=min(recalls, default=None))


def summarize(rows):
    good = [x for x in rows if x["completed"]]
    tp = sum(x["tp"] for x in good)
    cards = sum(x["cards"] for x in good)
    expected = sum(x["expected"] for x in good)
    def macro(key):
        values = [x[key] for x in good if x[key] is not None]
        return dict(n=len(values), value=mean(values) if values else None)
    segments = []
    for q in range(5):
        cells = [x["positions"][q] for x in good]
        n = sum(c["expected"] for c in cells)
        hits = sum(c["tp"] for c in cells)
        segments.append(dict(expected=n,tp=hits,recall=ratio(hits,n)))
    return dict(positions=segments, meetings=len(rows), completed=len(good), micro_precision=ratio(tp,cards),
                micro_recall=ratio(tp,expected), macro_precision=macro("precision"),
                macro_recall=macro("recall"), end_to_end_recall=ratio(tp,sum(x["expected"] for x in rows)),
                micro_f1=ratio(2*tp,cards+expected), macro_f1=macro("f1"))
