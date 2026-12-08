"""Independent abstract trace-coverage study. No target binary is executed."""
from pathlib import Path
from fractions import Fraction
import json,hashlib,time
ROOT=Path(__file__).resolve().parents[1]
def closure(edges,roots):
 frontier=set(roots);seen=set();steps=[]
 while frontier:
  successors={b for a,b in edges if a in frontier};new=successors-seen;seen|=new
  steps.append(dict(frontier=sorted(frontier),successors=sorted(successors),new=sorted(new),closure=sorted(seen)));frontier=new
 return seen,steps

def describe(ids,traces,target):
 nodes=set();edges=set();cost=0
 for i in ids:
  t=traces[i];nodes|=set(t['walk'])&target;edges|={(a,b) for a,b in zip(t['walk'],t['walk'][1:]) if a in target and b in target};cost+=t['cost']
 return dict(selected=list(ids),cost=cost,nodes=sorted(nodes),node_count=len(nodes),edges=[list(x) for x in sorted(edges)],edge_count=len(edges))

def static(traces,target,budget,ratio=False):
 count={t['id']:len(set(t['walk'])&target) for t in traces}
 order=sorted(count,key=lambda i:(-Fraction(count[i],traces[i]['cost']) if ratio else -count[i],-count[i] if ratio else 0,traces[i]['cost'],i))
 selected=[];spent=0;steps=[]
 for i in order:
  fit=spent+traces[i]['cost']<=budget;before=set(v for j in selected for v in traces[j]['walk'])&target;new=(set(traces[i]['walk'])&target)-before
  steps.append(dict(candidate=i,spent_before=spent,cost=traces[i]['cost'],individual_count=count[i],new_nodes=sorted(new),fits=fit,taken=fit))
  if fit:selected.append(i);spent+=traces[i]['cost']
 return dict(**describe(selected,traces,target),ranking=order,steps=steps)

def marginal(traces,target,budget):
 selected=[];covered=set();spent=0;steps=[]
 while True:
  candidates=[]
  for t in traces:
   if t['id'] in selected:continue
   new=(set(t['walk'])&target)-covered;ratio=Fraction(len(new),t['cost'])
   candidates.append(dict(id=t['id'],cost=t['cost'],fits=spent+t['cost']<=budget,new_nodes=sorted(new),gain=len(new),ratio=f'{ratio.numerator}/{ratio.denominator}'))
  eligible=[x for x in candidates if x['fits'] and x['gain']>0]
  chosen=min(eligible,key=lambda x:(-Fraction(x['ratio']),-x['gain'],x['cost'],x['id']))['id'] if eligible else None
  steps.append(dict(selected_before=selected.copy(),spent_before=spent,covered_before=sorted(covered),candidates=candidates,chosen=chosen))
  if chosen is None:break
  selected.append(chosen);covered|=set(traces[chosen]['walk'])&target;spent+=traces[chosen]['cost']
 return dict(**describe(selected,traces,target),steps=steps)

def run(inputs):
 families=[]
 for family in inputs['families']:
  target,steps=closure(family['edges'],family['roots']);traces=family['traces'];subsets=[]
  for mask in range(256):subsets.append(dict(mask=mask,**describe([i for i in range(8) if mask&(1<<i)],traces,target)))
  contexts=[]
  for b in family['budgets']:
   feasible=[x for x in subsets if x['cost']<=b];best=max(x['node_count'] for x in feasible);allbest=[x for x in feasible if x['node_count']==best];cost=min(x['cost'] for x in allbest);ties=[x for x in allbest if x['cost']==cost];winner=min(ties,key=lambda x:x['selected'])
   policies=dict(individual=static(traces,target,b),individual_per_cost=static(traces,target,b,True),marginal=marginal(traces,target,b),optimal=winner)
   contexts.append(dict(budget=b,policies=policies,oracle=dict(node_count=best,min_cost=cost,all_maximum_subsets=[x['mask'] for x in allbest],minimum_cost_maximum_subsets=[x['mask'] for x in ties]),regrets={k:best-v['node_count'] for k,v in policies.items()}))
  families.append(dict(id=family['id'],target=sorted(target),reachability_steps=steps,subsets=subsets,contexts=contexts))
 contexts=[x for f in families for x in f['contexts']]
 summary=dict(families=len(families),contexts=len(contexts),subsets=len(families)*256,individual_suboptimal=sum(x['regrets']['individual']>0 for x in contexts),ratio_suboptimal=sum(x['regrets']['individual_per_cost']>0 for x in contexts),marginal_suboptimal=sum(x['regrets']['marginal']>0 for x in contexts),marginal_better_than_individual=sum(x['policies']['marginal']['node_count']>x['policies']['individual']['node_count'] for x in contexts),marginal_worse_than_individual=sum(x['policies']['marginal']['node_count']<x['policies']['individual']['node_count'] for x in contexts),marginal_ties_individual=sum(x['policies']['marginal']['node_count']==x['policies']['individual']['node_count'] for x in contexts))
 return dict(schema=1,families=families,summary=summary)

def main():
 seal=json.loads((ROOT/'analysis/protocol-seal.json').read_text())
 for name in ['inputs','protocol']:assert hashlib.sha256((ROOT/f'study/{name}.json').read_bytes()).hexdigest()==seal[name+'_sha256']
 inputs=json.loads((ROOT/'study/inputs.json').read_text());start=time.perf_counter();out=run(inputs);raw=(json.dumps(out,sort_keys=True,separators=(',',':'))+'\n').encode();(ROOT/'results/study.json').write_bytes(raw)
 report=dict(**out['summary'],bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),elapsed_seconds=time.perf_counter()-start);(ROOT/'analysis/primary-run.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
