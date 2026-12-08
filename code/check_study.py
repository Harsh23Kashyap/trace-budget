"""Independent Boolean-closure, bit-mask and budget-DP validator."""
from pathlib import Path
from fractions import Fraction as F
import json,hashlib,time,copy
ROOT=Path(__file__).resolve().parents[1]
def reachable(nodes,edges,roots):
 index={n:i for i,n in enumerate(nodes)};rows=[0]*len(nodes)
 for a,b in edges:rows[index[a]]|=1<<index[b]
 for k in range(len(nodes)):
  for j in range(len(nodes)):
   if rows[j]>>k&1:rows[j]|=rows[k]
 mask=0
 for root in roots:mask|=rows[index[root]]
 return {n for n in nodes if mask>>index[n]&1}
def bits(values,index):return sum(1<<index[v] for v in set(values))
def dp_options(masks,costs,budget):
 states={0:(0,())}
 for j,(mask,cost) in enumerate(zip(masks,costs)):
  for seen,(spent,ids) in list(states.items()):
   if spent+cost>budget:continue
   candidate=(spent+cost,ids+(j,));key=seen|mask
   if key not in states or candidate<states[key]:states[key]=candidate
 return states

def check(inputs,out,controls=False):
 assert out['schema']==1 and len(inputs['families'])==len(out['families'])==108
 totals=dict(families=108,contexts=0,subsets=0,individual_suboptimal=0,ratio_suboptimal=0,marginal_suboptimal=0,marginal_better_than_individual=0,marginal_worse_than_individual=0,marginal_ties_individual=0)
 counts=dict(valid_trace_transitions=0,reachability_steps=0,greedy_candidate_scores=0,dp_masks=0,invariance_controls=0)
 for family,r in zip(inputs['families'],out['families']):
  assert r['id']==family['id'];nodes=family['nodes'];graph={tuple(e) for e in family['edges']};target=reachable(nodes,family['edges'],family['roots']);assert r['target']==sorted(target);assert not {1000,1001}&target
  frontier=set(family['roots']);seen=set();expected=[]
  while frontier:
   nxt={b for a,b in graph if a in frontier};new=nxt-seen;seen|=new;expected.append(dict(frontier=sorted(frontier),successors=sorted(nxt),new=sorted(new),closure=sorted(seen)));frontier=new
  assert r['reachability_steps']==expected and seen==target;counts['reachability_steps']+=len(expected)
  traces=family['traces'];assert len(traces)==8;costs=[t['cost'] for t in traces];assert all(type(c) is int and c>0 for c in costs)
  node_index={n:i for i,n in enumerate(nodes)};edge_list=sorted(graph);edge_index={e:i for i,e in enumerate(edge_list)}
  masks=[];edge_masks=[]
  for j,t in enumerate(traces):
   assert t['id']==j and t['walk'][0]==0
   transitions=list(zip(t['walk'],t['walk'][1:]));assert all(e in graph for e in transitions);counts['valid_trace_transitions']+=len(transitions)
   masks.append(bits((n for n in t['walk'] if n in target),node_index));edge_masks.append(bits((e for e in transitions if e[0] in target and e[1] in target),edge_index))
  def properties(ids):
   assert len(ids)==len(set(ids)) and all(type(j)is int and 0<=j<8 for j in ids)
   nm=em=spent=0
   for j in ids:nm|=masks[j];em|=edge_masks[j];spent+=costs[j]
   return dict(selected=list(ids),cost=spent,nodes=[n for n in nodes if nm>>node_index[n]&1],node_count=nm.bit_count(),edges=[list(e) for e in edge_list if em>>edge_index[e]&1],edge_count=em.bit_count())
  def verify_properties(saved,budget):
   result=properties(saved['selected']);assert all(saved[k]==v for k,v in result.items());assert saved['cost']<=budget;return result
  assert len(r['subsets'])==256
  for mask,s in enumerate(r['subsets']):
   ids=[j for j in range(8) if mask>>j&1];assert s==dict(mask=mask,**properties(ids));totals['subsets']+=1
  assert len(r['contexts'])==4
  for b,context in zip(family['budgets'],r['contexts']):
   assert context['budget']==b;policies=context['policies'];assert set(policies)=={'individual','individual_per_cost','marginal','optimal'}
   for policy in policies.values():verify_properties(policy,b)
   counts_at=[x.bit_count() for x in masks]
   for name,ratio in [('individual',False),('individual_per_cost',True)]:
    order=sorted(range(8),key=lambda j:(-F(counts_at[j],costs[j]) if ratio else -counts_at[j],-counts_at[j] if ratio else 0,costs[j],j));saved=policies[name];assert saved['ranking']==order
    chosen=[];spent=covered=0;steps=[]
    for j in order:
     new=masks[j]&~covered;fit=spent+costs[j]<=b;steps.append(dict(candidate=j,spent_before=spent,cost=costs[j],individual_count=counts_at[j],new_nodes=[n for n in nodes if new>>node_index[n]&1],fits=fit,taken=fit))
     if fit:chosen.append(j);spent+=costs[j];covered|=masks[j]
    assert saved['selected']==chosen and saved['steps']==steps
   chosen=[];spent=covered=0;steps=[]
   while True:
    candidates=[]
    for j in range(8):
     if j in chosen:continue
     new=masks[j]&~covered;q=F(new.bit_count(),costs[j]);candidates.append(dict(id=j,cost=costs[j],fits=spent+costs[j]<=b,new_nodes=[n for n in nodes if new>>node_index[n]&1],gain=new.bit_count(),ratio=f'{q.numerator}/{q.denominator}'))
    fits=[c for c in candidates if c['fits'] and c['gain']];pick=min(fits,key=lambda c:(-F(c['ratio']),-c['gain'],c['cost'],c['id']))['id'] if fits else None
    steps.append(dict(selected_before=chosen.copy(),spent_before=spent,covered_before=[n for n in nodes if covered>>node_index[n]&1],candidates=candidates,chosen=pick));counts['greedy_candidate_scores']+=len(candidates)
    if pick is None:break
    chosen.append(pick);spent+=costs[pick];covered|=masks[pick]
   assert policies['marginal']['selected']==chosen and policies['marginal']['steps']==steps
   states=dp_options(masks,costs,b);counts['dp_masks']+=len(states);best=max(mask.bit_count() for mask in states);winner=min((v for mask,v in states.items() if mask.bit_count()==best));assert policies['optimal']['node_count']==best and policies['optimal']['cost']==winner[0] and tuple(policies['optimal']['selected'])==winner[1]
   subset_max=[s for s in r['subsets'] if s['cost']<=b and s['node_count']==best];mincost=min(s['cost'] for s in subset_max);assert context['oracle']==dict(node_count=best,min_cost=mincost,all_maximum_subsets=[s['mask'] for s in subset_max],minimum_cost_maximum_subsets=[s['mask'] for s in subset_max if s['cost']==mincost])
   assert context['regrets']=={k:best-v['node_count'] for k,v in policies.items()}
   totals['contexts']+=1
   for key,policy in [('individual_suboptimal','individual'),('ratio_suboptimal','individual_per_cost'),('marginal_suboptimal','marginal')]:totals[key]+=context['regrets'][policy]>0
   a=policies['marginal']['node_count'];z=policies['individual']['node_count'];totals['marginal_better_than_individual']+=a>z;totals['marginal_worse_than_individual']+=a<z;totals['marginal_ties_individual']+=a==z
  if controls:
   relabel=lambda n:3*n+7
   assert reachable([relabel(n) for n in nodes],[(relabel(a),relabel(b)) for a,b in graph],[relabel(n) for n in family['roots']])=={relabel(n) for n in target}
   assert reachable(nodes,family['edges'][::-1],family['roots'])==target;counts['invariance_controls']+=2
 assert totals==out['summary'];return dict(**totals,**counts)
def main():
 start=time.perf_counter();i=json.loads((ROOT/'study/inputs.json').read_text());raw=(ROOT/'results/study.json').read_bytes();o=json.loads(raw);counts=check(i,o,True)
 assert reachable([0,1],[(0,1)],[0])=={1};assert reachable([1,2],[(1,2),(2,1)],[1])=={1,2}
 for masks,costs,b,expected in [([0,0],[1,1],2,0),([3,3],[1,1],2,2),([1,2],[1,1],2,2)]:assert max(x.bit_count() for x in dp_options(masks,costs,b))==expected
 rejected=[]
 for kind in ['closure','covered_nodes','cost','greedy_choice','oracle_optimum']:
  bad=copy.deepcopy(o)
  if kind=='closure':bad['families'][0]['target'].append(1000)
  elif kind=='covered_nodes':bad['families'][0]['contexts'][0]['policies']['individual']['nodes'].append(1000)
  elif kind=='cost':bad['families'][0]['contexts'][0]['policies']['individual']['cost']+=1
  elif kind=='greedy_choice':bad['families'][0]['contexts'][0]['policies']['marginal']['steps'][0]['chosen']=7
  else:bad['families'][0]['contexts'][0]['oracle']['node_count']+=1
  try:check(i,bad)
  except AssertionError:rejected.append(kind)
  else:raise AssertionError('Undetected mutation: '+kind)
 report=dict(status='passed',study_sha256=hashlib.sha256(raw).hexdigest(),counts=counts,known_answer_controls=5,rejected_mutants=rejected,elapsed_seconds=time.perf_counter()-start);(ROOT/'results/validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
