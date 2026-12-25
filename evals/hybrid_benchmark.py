"""Live duplicate-only comparisons on synthetic development predictions."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from threading import local
from time import perf_counter
import argparse
import json
import os
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import requests
import app
import dedup
import hybrid
import jaccard
import reconciliation
from evals.repeat import measure


def probes():
    long = "version of the quarterly customer retention report to Finance"
    pairs = [
        ("stage", False, "Submit the draft "+long, "Submit the final "+long),
        ("verb", False, "Review the updated international travel expense policy for all teams",
         "Approve the updated international travel expense policy for all teams"),
        ("channels", False, "Publish the updated annual customer service report on the internal portal",
         "Publish the updated annual customer service report on the external portal"),
        ("editions", False, "Send the first version of the weekly project status report to HR",
         "Send the second version of the weekly project status report to HR"),
        ("alias", True, "Email the purchase order to Procurement", "Send Procurement the PO"),
        ("summary", True, "Distribute the project recap to everyone", "Share the meeting summary with the team"),
        ("lexical", True, "Send the revised project budget to Finance", "Send the revised project budget to Finance for review"),
        ("identical", True, "File the travel receipts", "File the travel receipts"),
    ]
    for name, same, a, b in pairs:
        q = "Omar: I'll " + a[0].lower() + a[1:]
        if name=="alias":
            q += ". The PO is going by email"
        elif name=="summary":
            q += ". That's the meeting summary the team requested"
        elif name=="lexical":
            q += " for review"
        elif a!=b:
            q += ". I'll " + b[0].lower()+b[1:]
        if name=="stage":
            q = "Omar: I'll submit the draft version of the quarterly customer retention report to Finance on Thursday. I'll submit the final version of the quarterly customer retention report to Finance on Thursday."
        q += "."
        def card(task):
            return dict(task=task, owner="Omar", deadline=None, recipient=None, evidence=[q],
                        predictions={}, agreement={}, required_fields=[], needs_review=False, mandatory=False)
        items = [card(a),card(b)]
        if name=="stage":
            for item in items:
                item.update(deadline="Thursday",recipient="Finance")
        yield name,q,items,[0,0 if same else 1]
    a = "Omar: I'll email the purchase order to Procurement."
    b = "Omar: To reiterate, I'll send Procurement the PO."
    yield "separate-quotes", a+"\n"+b, [dict(card("Email the purchase order to Procurement"),evidence=[a]),
        dict(card("Send Procurement the PO"),evidence=[b])], [0,0]


def inputs(first, second):
    # Labels are local to the two reviewed snapshots. Negative IDs are spurious tasks.
    labels = {"1-review-approve":[0,1,0], "2-review-approve":[0,1,0], "1-undated":[0,1,0,1],
              "2-confirmed-and-unresolved":[0,1,0], "2-recipients":[0,1,0],
              "1-accepted-reassignment":[-1,0], "2-unresolved-proposal":[-1]}
    for folder, tag in [(first,"earlier"),(second,"recent")]:
        config = json.loads((folder/"config.json").read_text(encoding="utf8"))
        cases = {c["id"]:c for c in config["cases"]}
        if tag=="earlier":
            data = [(f.stem,json.loads(f.read_text(encoding="utf8"))["proposed"]["before"]["actions"])
                    for f in sorted(folder.glob("[0-9]*-*.json"))]
        else:
            labels = {"1-agenda-handoff":[0,1,1,2],"1-accepted-reassignment":[0,0],
                      "2-undated":[0,1,1],"2-unresolved-proposal":[-1],"2-accepted-reassignment":[-1,0],
                      "1-new-restated":[0,0,0,0]}
            data = []
            for line in (folder/"runs.jsonl").read_text(encoding="utf8").splitlines():
                row = json.loads(line)
                cards = [c for item in row["output"]["actions"] for c in item.get("merged_from",[item])]
                for c in cards:
                    c.pop("duplicate_check",None)
                    c.pop("possible_duplicate",None)
                    c["needs_review"] = c["mandatory"] or bool(c["required_fields"])
                data.append((str(row["repeat"])+"-"+row["case"],cards))
        for name,cards in data:
            case = cases[name.split("-",1)[1]]
            ids = labels.get(name,list(range(len(cards))))
            assert len(ids)==len(cards)
            yield tag+"-"+name,case["transcript"],cards,ids,len(case["expected_actions"])
    for name,q,cards,ids in probes():
        yield "probe-"+name,q,cards,ids,len(set(ids))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--live",required=True,action="store_true")
    parser.add_argument("--conditional-luna-only", action="store_true")
    parser.add_argument("--repeat-routed",action="store_true",
                        help="Repeat both hybrids twice on the ten cases routed in the initial trial")
    args=parser.parse_args()
    modes=["conditional-luna"] if args.conditional_luna_only else ["none","rules","jaccard","jaccard70","hybrid","luna","conditional-luna"]
    jobs=list(inputs(ROOT/"runs/paired-20261221T160943Z",ROOT/"runs/system-20261221T192542Z"))
    if args.repeat_routed:
        modes=["hybrid","conditional-luna"]
        jobs=[(str(n)+"-"+job[0],*job[1:]) for n in (2,3) for job in jobs
              if (job[0].startswith("probe-") and job[0]!="probe-identical")
              or job[0] in ("recent-1-new-restated","recent-1-new-recurring")]
    dest=ROOT/"runs"/datetime.now(timezone.utc).strftime("hybrid-%Y%m%dT%H%M%SZ")
    dest.mkdir()
    print(dest,flush=True)
    key=os.environ["OPENAI_API_KEY"]
    state=local()
    post=requests.post
    def trace(url,**kwargs):
        model=kwargs["json"]["model"]
        response=post(url,**kwargs)
        cost=measure(model,response.json().get("usage")) if response.ok else None
        state.calls.append(dict(model=model,status=response.status_code,cost=cost))
        return response

    def evaluate(job):
        name,q,cards,labels,expected=job
        row=dict(labels=labels,expected=expected,arms={})
        for mode in modes:
            state.calls=[]
            draft=dict(actions=deepcopy(cards))
            original=draft["actions"]
            start=perf_counter()
            if mode=="hybrid": hybrid.reconcile(draft,q,key,app.structured_request)
            if mode=="conditional-luna": hybrid.reconcile(draft,q,key,app.structured_request,"gpt-6-luna")
            if mode=="luna": dedup.check_duplicates(draft,q,key,app.structured_request,"gpt-6-luna")
            if mode=="rules": reconciliation.reconcile(draft)
            if mode in ("jaccard","jaccard70"):
                jaccard.reconcile(draft, threshold=0.70 if mode=="jaccard70" else 0.80)
            elapsed=perf_counter()-start
            ids={id(c):i for i,c in enumerate(original)}
            groups=[[ids[id(x)] for x in c.get("merged_from",[c])] for c in draft["actions"]]
            assert sorted(i for g in groups for i in g)==list(range(len(cards)))
            row["arms"][mode]=dict(groups=groups,seconds=elapsed,calls=state.calls,output=draft)
        (dest/(name+".json")).write_text(json.dumps(row),encoding="utf8")
        return name
    with patch.object(requests,"post",trace), ThreadPoolExecutor(max_workers=3) as pool:
        for name in pool.map(evaluate,jobs):
            print(name,flush=True)


if __name__=="__main__":
    main()
