from probe import *
import agents.tracing as tracing
from agents.tracing.provider import DefaultTraceProvider
records=[];names={}
class Collector:
 def on_trace_start(self,t):names[t.trace_id]=t.name
 def on_trace_end(self,t):pass
 def on_span_start(self,s):pass
 def on_span_end(self,s):records.append(s.export())
 def shutdown(self):pass
 def force_flush(self):pass
private=DefaultTraceProvider()
private.set_processors([Collector()])
private.set_disabled(False)
cases=[(4999,{},200),(5000,{},200),(5001,{'meeting_review':95},200),(5000,{'meeting_review':95,'extraction_recovery':121},502)]
with patch('agents.tracing.create.get_trace_provider',return_value=private),patch.object(tracing,'get_trace_provider',return_value=private),patch.object(tracing,'set_tracing_export_api_key'),patch.dict(app.app.config,TRACKER_TRACING=True,SYNTHETIC_TRACE=True):
 for n,lag,expect in cases:
  status,o,c,p=send(n,3,5,lag)
  assert status==expect
  tid=o['trace_id'];assert ('D3B-5' if n>=5000 else 'D3B-3') in names[tid]
  spans=[s['span_data'] for s in records if s['trace_id']==tid]
  route,=[s['data'] for s in spans if s['name']=='Workload router']
  assert route['tokens']==n and route['segment']==p.name
  outcome,=[s['data'] for s in spans if s['name']=='Meeting outcome']
  assert outcome['outcome']==('failed' if status==502 else 'recovered' if lag else 'success')
  print(route['segment'],n,status,outcome['outcome'])
assert 'Nina' not in json.dumps(records) and 'memo 1' not in json.dumps(records)
print('local traces',len(names),len(records))
for p in (shadow.small,shadow.large):
 for mode,t in [('full debate',p.extractor+p.rounds*p.debate+p.review+p.luna),('stall',p.extractor+p.recovery+p.luna)]:
  print(p.name,mode,t,p.assess(t,0))
 assert p.assess(p.deadline,0)[0]=='deadline'
