import os,sys,socket
def offline(event,args):
 if event in ('socket.connect','socket.getaddrinfo','socket.sendto'):
  raise AssertionError('Network forbidden')
sys.addaudithook(offline)
os.environ['OPENAI_API_KEY']='dummy'
from pathlib import Path
import csv,json,requests,unittest
from unittest.mock import patch,Mock
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
import shadow,app
from evals.task_density import comparison
from evals.repeat import measure
base=Path(__file__).resolve().parent/'runs'
enc=shadow.local_encoding()
assert enc
app.app.config.update(TESTING=True,TRACKER_TRACING=False)
def send(n,k,agree=999,lag=None,luna=False):
 lag=lag or {}
 calls=[]
 text0="Nina: I'll file memo 1 Friday. Omar: I'll take over."
 lines=[text0]+[f"Tim: I'll file memo {i} Friday." for i in range(2,k+1)]
 if luna:lines=["Ash: I will archive the signed agreement."]*2
 text='\n'.join(lines)
 text+=' OK'*(n-len(enc.encode_ordinary(text)))
 assert len(enc.encode_ordinary(text))==n
 def draft(i):return dict(task='File memo '+str(i+1) if not luna else ['File contract','Archive signed agreement'][i],owner='Ash' if luna else ('Omar' if not i else 'Tim'),deadline=None if luna else 'Friday',evidence=[lines[i]],recipient=None)
 def mockpost(url,**kwargs):
  body=kwargs['json'];model=body['model']
  if url.endswith('embeddings'):
   rows=[dict(index=i,embedding=[1,0] if luna else [int(i==j) for j in range(len(body['input']))]) for i in range(len(body['input']))]
   return Mock(json=lambda:dict(data=rows))
  name=body['text']['format']['name']; timeout=kwargs['timeout'][1]
  delay=lag.get((name,model),lag.get(name,1))
  call=dict(stage=name,model=model,timeout=timeout,timed_out=delay>timeout)
  calls.append(call)
  if delay>timeout:raise requests.ReadTimeout()
  if name=='meeting_review':
   items=[draft(i) for i in range(k)]
   if model==app.MODELS[0] and not luna:items[0]['owner']='Nina'
   ans=dict(actions=items,questions=[])
  elif name=='targeted_debate':
   b=json.loads(body['input'])
   assert len(b['disputes'])==1
   vote=dict(index=b['disputes'][0]['index'],owner='Omar' if b['round']>=agree or b['role'] else 'Nina',verdict='keep',deadline=None,evidence=[lines[0]],challenge='Check handoff')
   ans=dict(votes=[vote])
  elif name=='field_review':ans=dict(decisions=[],links=[])
  elif name=='extraction_recovery':ans=dict(actions=[dict(draft(i),uncertain_fields=[]) for i in range(k)],questions=[],repairs=[])
  elif name=='semantic_duplicate_review':ans=dict(distinct_ids=[],groups=[dict(ids=[0,1],quote=lines[0],reason='One agreement',decision='merge')])
  else:raise AssertionError(name)
  raw=json.dumps(ans)
  inp=sum(len(enc.encode_ordinary(s)) for s in [body['input'],body['instructions'],json.dumps(body['text'])])
  out=len(enc.encode_ordinary(raw))
  usage=dict(input_tokens=inp,output_tokens=out)
  call['cost']=measure(model,usage)
  return Mock(json=lambda:dict(status='completed',output=[dict(type='message',content=[dict(type='output_text',text=raw)])],usage=usage))
 with patch('requests.post',side_effect=mockpost):
  response=app.app.test_client().post('/extract',json=dict(model=app.MODELS[0],second_model=app.MODELS[1],transcript=text,weighted_matching=True,review_model=app.reviewer.SOL,hybrid_model=app.dedup.MODEL))
 p=shadow.policy()
 for c in calls:
  expected=30 if n<5000 else {'meeting_review':90,'targeted_debate':60,'field_review':90,'extraction_recovery':120,'semantic_duplicate_review':90}[c['stage']]
  assert c['timeout']==expected,c
 return response.status_code,response.json,calls,p
def grid():
 result=[]
 for n in [500,1000,2000,3000,4000,4999,5000,5001,10000,20000,30000,40000,50000]:
  for k in [3,10,25,50]:
   if (n,k)==(500,50):continue
   status,o,c,p=send(n,k)
   rounds=3 if n<5000 else 5
   assert status==200 and len(o['actions'])==k,(n,k,status,o.get('error'),len(o.get('actions',[])))
   assert o['debate']['rounds']==rounds and o['debate']['remaining']==1,(n,k,o['debate'])
   assert sum(q['stage']=='targeted_debate' for q in c)==rounds*2 and sum(q['stage']=='field_review' for q in c)==1
   assert sum(a['needs_review'] for a in o['actions'])==1
   cost=sum(q['cost'] for q in c)
   result.append(dict(**comparison(n,k,len(o["actions"])),tokens=n,tasks=k,tier=p.name,rounds=rounds,debate_calls=rounds*2,SOL=1,uncached_mock_cost=round(cost,5),shadow_band=p.assess(1,cost)[1]))
 print('grid passed',len(result),Counter((x['tier'],x['shadow_band']) for x in result))
 base.mkdir(exist_ok=True)
 with (base/'offline-grid25.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=result[0]);w.writeheader();w.writerows(result)
def tests():
 for n in (4999,5000):
  extended=n==5000
  for agree in (1,3,4,5,6):
   status,o,c,p=send(n,3,agree)
   assert status==200 and o['debate']['rounds']==min(agree,p.rounds)
   assert any(q['stage']=='field_review' for q in c)==(agree>p.rounds)
  for delay in (31,91):
   for side in [app.MODELS[:1],app.MODELS[1:],app.MODELS]:
    status,o,c,p=send(n,3,1,{('meeting_review',m):delay for m in side})
    assert status==200 and bool(o.get('recovery'))==(delay>p.extractor)
  for delay in (31,121):
   status,o,c,p=send(n,3,1,{'meeting_review':95,'extraction_recovery':delay})
   assert status==(200 if delay<=p.recovery else 502)
  for stage in ('targeted_debate','field_review','semantic_duplicate_review'):
   for duration in (31,95):
    status,o,c,p=send(n,2,lag={stage:duration},luna=stage.startswith('semantic'))
    assert any(q['stage']==stage and q['timed_out']==(duration>p.timeout(stage)) for q in c)
    assert status==(502 if stage=='field_review' and duration>p.review else 200),(status,stage,duration)
    if stage.startswith('semantic'):
     assert len(o['actions'])==(2 if duration>p.luna else 1)
     if duration>p.luna:assert all(x['needs_review'] for x in o['actions'])
  for seconds,want in [(p.latency,'ok'),(p.latency+.01,'delayed'),(p.deadline-.01,'delayed'),(p.deadline,'deadline')]:
   assert p.assess(seconds,0)[0]==want
  for value,want in [(p.cost,'ok'),(p.cost+.0001,'above target'),(p.warning,'above target'),(p.warning+.0001,'elevated'),(p.ceiling,'elevated'),(p.ceiling+.0001,'over ceiling'),(None,'unknown'),(-1,'unknown'),(float('nan'),'unknown')]:
   assert p.assess(0,value)[1]==want
 print('controlled paths passed')
if __name__=='__main__':tests();grid()
