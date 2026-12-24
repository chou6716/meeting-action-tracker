from contextvars import ContextVar
from dataclasses import dataclass
from token_budget import local_encoding
from flask import has_request_context, g
from tracker_tracing import stage
from math import isfinite
@dataclass(frozen=True)
class Policy:
    name:str
    rounds:int
    extractor:int
    debate:int
    review:int
    recovery:int
    luna:int
    latency:int
    deadline:int
    cost:float
    warning:float
    ceiling:float
    def timeout(self,stage):
        return dict(meeting_review=self.extractor,targeted_debate=self.debate,
            field_review=self.review,question_review=self.review,
            extraction_recovery=self.recovery,semantic_duplicate_review=self.luna)[stage]
    def assess(self,t,c):
        elapsed='deadline' if t>=self.deadline else 'delayed' if t>self.latency else 'ok'
        if type(c) not in (float,int) or not isfinite(c) or c<0: return elapsed,'unknown'
        return elapsed,('over ceiling' if c>self.ceiling else 'elevated' if c>self.warning else 'above target' if c>self.cost else 'ok')
small=Policy('standard',3,30,30,30,30,30,15,90,.02,.05,.1)
large=Policy('extended',5,90,60,90,120,90,300,420,.5,.75,1.)
current=ContextVar('tier',default=small)
def policy():return current.get()
def count_tokens(text):
    enc=local_encoding()
    if enc is None:raise RuntimeError('need tokenizer')
    return len(enc.encode_ordinary(text))

def route(text):
    return route_tokens(count_tokens(text))

def route_tokens(n):
    p=large if n>=5000 else small
    current.set(p)
    return p
