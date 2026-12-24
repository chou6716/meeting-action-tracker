"""Network-denied synthetic preflight. No real model performance is measured."""
import sys
if not __debug__:
    raise RuntimeError("Validation requires assertions")
from probe import app, enc, base, shadow  # installs socket audit guard and dummy key
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import csv
import json
from unittest.mock import Mock, patch

import agents.tracing as tracing
from agents.tracing.provider import DefaultTraceProvider
import debate
import hybrid
import graph_batching
from token_budget import Budget
from evals.repeat import measure
from evals.stress import digest, execute, report
from evals.stress_data import build
from evals.task_density import plan


class Collector:
    def __init__(self):
        self.records = []
    def on_trace_start(self,t): pass
    def on_trace_end(self,t): pass
    def on_span_start(self,s): pass
    def on_span_end(self,s): self.records.append(s.export())
    def shutdown(self): pass
    def force_flush(self): pass


def count(s):
    return len(enc.encode_ordinary(s))


def response(case, url, **kwargs):
    body = kwargs["json"]
    if url.endswith("embeddings"):
        texts = body["input"]
        rows = [dict(index=i,embedding=[int(j==i) for j in range(len(texts))])
                for i in range(len(texts))]
        data = dict(data=rows,usage=dict(prompt_tokens=sum(map(count,texts))))
    else:
        name = body["text"]["format"]["name"]
        assert "expected_actions" not in body["input"]
        assert kwargs["timeout"][1] == shadow.policy().timeout(name)
        if name == "meeting_review":
            fields = ("task","owner","deadline","recipient","evidence")
            items = [{k:item[k] for k in fields} for item in case["expected_actions"]]
            answer = dict(actions=items,questions=[])
        elif name == "semantic_duplicate_review":
            answer = dict(groups=[],distinct_ids=[x["id"] for x in json.loads(body["input"])["cards"]])
        elif name == "field_review":
            answer = dict(decisions=[],links=[])
        else:
            raise AssertionError(name)
        raw = json.dumps(answer)
        usage = dict(input_tokens=count(body["input"])+count(body["instructions"])+count(json.dumps(body["text"])),
                     output_tokens=count(raw))
        data = dict(status="completed",usage=usage,
                    output=[dict(type="message",content=[dict(type="output_text",text=raw)])])
    return Mock(status_code=200,ok=True,json=lambda:data)


def estimate(case, row):
    # Simulate all cards competing for review as a chain of potential duplicates.
    cards = [dict(hybrid.reviewer_card(x),id=i) for i,x in enumerate(row["baseline"]["actions"])]
    k = len(cards)
    payload = dict(transcript=case["transcript"], cards=cards,
                   candidate_pairs=[(i-1,i) for i in range(1,k)],compound_pairs=[],replacement_pairs=[])
    budget = Budget.for_request(app.luna_window(),hybrid.PROMPT,hybrid.Plan)
    required = budget.required(payload)
    # A transcript that already exceeds the allowance cannot fit in any subgraph.
    minimum = budget.required(dict(payload,cards=[],candidate_pairs=[]))
    if minimum > budget.limit:
        batches, blocked = [], set(range(k))
    else:
        batches, blocked, _ = graph_batching.partition(payload,budget)
    assert all(budget.required(b) <= budget.limit for b in batches)
    def price(model, inp, out):
        return measure(model, dict(input_tokens=inp, output_tokens=out))
    luna = sum(price(app.dedup.MODEL,budget.required(b)-96*len(b["cards"]),96*len(b["cards"]))
               for b in batches)
    base_cost = sum(c["cost_usd"] for c in row["calls"] if c["model"] != app.reviewer.SOL
                    and c["model"] != app.dedup.MODEL)
    usage = next(c["usage"] for c in row["calls"] if c["stage"] == "meeting_review")
    extract = usage["input_tokens"]+usage["output_tokens"]
    source = count(json.dumps(case["transcript"]))
    def request(prompt,schema,per_card):
        return source+count(prompt)+count(json.dumps(schema.model_json_schema()))+256+per_card*k
    debate_in = request(debate.PROMPT,debate.Votes,350)
    sol_in = request(app.reviewer.PROMPT,app.reviewer.Batch,400)
    recovery_in = request(app.RECOVERY_PROMPT,app.RecoveryResult,100)
    exchange = sum(price(model,debate_in,100*k) for model in app.MODELS)
    sol = price(app.reviewer.SOL,sol_in,180*k)
    recovery = price(app.reviewer.SOL,recovery_in,120*k)
    policy = shadow.policy()
    # Historical density run: 31 debate rounds and 10 SOL calls over 20 attempts.
    typical = base_cost+1.55*exchange+0.5*sol
    stress = base_cost+max(policy.rounds*exchange+sol,recovery)+luna
    return dict(extractor_tokens=extract, debate_tokens=debate_in+100*k,
                sol_tokens=sol_in+180*k, recovery_tokens=recovery_in+120*k,
                luna_minimum=minimum, luna_tokens=required, luna_budget=budget.limit, projected_batches=len(batches),
                blocked_cards=len(blocked), optimistic_usd=round(base_cost,6),
                historical_mix_usd=round(typical,6), stress_usd=round(stress,6),
                cost_band=policy.assess(0,typical)[1], ceiling=policy.ceiling)


def run(folder):
    folder.mkdir(parents=True,exist_ok=False)
    collector = Collector()
    private = DefaultTraceProvider()
    private.set_processors([collector])
    private.set_disabled(False)
    manifest, rows, audit = {}, [], []
    with ExitStack() as stack:
        for target in ("agents.tracing.create.get_trace_provider","agents.tracing.get_trace_provider"):
            stack.enter_context(patch(target,return_value=private))
        stack.enter_context(patch.object(tracing,"set_tracing_export_api_key"))
        for design in plan():
            case = build(design,enc)
            key = case["id"]
            manifest[key] = digest(case)
            (folder/(key+".json")).write_text(json.dumps(case), encoding="utf8")
            collector.records.clear()
            with patch("requests.post",side_effect=lambda url,**kw:response(case,url,**kw)):
                metrics,row = execute(case,"dummy")
            assert metrics["completed"] and metrics["tp"] == design["expected_tasks"], (key,metrics)
            assert metrics["owner_accuracy"] == metrics["deadline_accuracy"] == 1
            assert metrics["unpriced"] == 0 and metrics["cards"] == metrics["tp"]
            spans = [r["span_data"] for r in collector.records if r["trace_id"] == metrics["trace_id"]]
            outcome, = [s["data"] for s in spans if s["name"]=="Meeting outcome"]
            evaluation, = [s["data"] for s in spans if s["name"]=="Synthetic benchmark evaluation"]
            assert evaluation["positions"] == metrics["positions"]
            assert outcome["density"]["stages"]["final"]["tasks"] == metrics["tp"]
            assert not any(x["evidence"][0] in json.dumps(spans) for x in case["expected_actions"])
            audit.append(dict(mode="mock",**case["audit"],**estimate(case,row),spans=len(spans)))
            rows.append(dict(mode="mock",**metrics))
            print(key, len(spans),audit[-1]["projected_batches"],flush=True)
    assert len(manifest)==len(rows)==len(set(x["trace_id"] for x in rows))==62
    assert sum(r["expected"] for r in rows)==1286
    report(rows,folder)
    with (folder/"preflight.csv").open("w",encoding="utf8",newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=audit[0])
        writer.writeheader()
        writer.writerows(audit)
    data = json.dumps(manifest,sort_keys=True,indent=2).encode()
    (folder/"manifest.json").write_bytes(data)
    print("Frozen synthetic fixture digest",sha256(data).hexdigest())


if __name__=="__main__":
    if Path(sys.argv[1]).name != sys.argv[1] or sys.argv[1] in (".",".."):
        raise ValueError("Use a new run name")
    run(base/sys.argv[1])
