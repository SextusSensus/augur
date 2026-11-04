"""Round 373 independent capacity sweep over the frozen refined mesh."""
import ctypes as C,importlib.util,itertools,pathlib
R=pathlib.Path(__file__).resolve().parents[1]
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r371_for_373','371_lineage_preserving_generator_budget_harness.py')
def candidates(x,k):
 ids=[z for z in range(x.ng)if x.gids[z] not in (x.rqid,x.rjid)]
 for n in range(min(k,len(ids))+1):
  for keep in itertools.combinations(ids,n):
   dq=sum(abs(x.gq[z])for z in range(x.ng)if z not in keep);dj=sum(abs(x.gj[z])for z in range(x.ng)if z not in keep)
   gens=tuple([(x.gids[z],x.gq[z],x.gj[z])for z in keep]+[(x.rqid,dq,0.),(x.rjid,0.,dj)])
   yield(tuple(x.gids[z]for z in keep),dq,dj,gens,x.kgid,x.rqid,x.rjid)
def feasible(prev,cur,pc,prev_src):
 w=pc.end-pc.start;cm={z[0]:(z[1],z[2])for z in cur[3]};rq=rj=0
 for gid,gq,gj in prev[3]:
  p=(gq+w*gj,gj)
  if cm.get(gid)!=p:rq+=abs(p[0]);rj+=abs(p[1])
 if prev_src.kr>0:
  p=(.5*w*w*prev_src.kr,w*prev_src.kr)
  if cm.get(prev_src.kgid)!=p:rq+=abs(p[0]);rj+=abs(p[1])
 bq=next((gq for gid,gq,gj in cur[3]if gid==cur[5]),0.);bj=next((gj for gid,gq,gj in cur[3]if gid==cur[6]),0.)
 return bq>=rq and bj>=rj
def sweep(lib,k):
 r,i,keep=h.fixture(lib);red=i.bi.contents;pi=red.ci.contents.pi.contents;groups={}
 for z in range(red.ns):
  x=red.sets[z];c=next(pi.cells[j]for j in range(pi.ncell)if pi.cells[j].cell==x.cell);groups.setdefault((x.partition,x.sid,x.contact),[]).append((c.order,c,x))
 details=[];maximum=0
 for key,seq in groups.items():
  seq.sort();states=[]
  for pos,(order,cell,x) in enumerate(seq):
   opts=list(candidates(x,k))
   if pos==0:states=[(o,o[1],o[2],(o[0],))for o in opts]
   else:
    nxt=[];pc=seq[pos-1][1];ps=seq[pos-1][2]
    for prev,lq,lj,path in states:
     for o in opts:
      if feasible(prev,o,pc,ps):
       nq=lq+(pc.end-pc.start)*lj+o[1];nj=lj+o[2];nxt.append((o,nq,nj,path+(o[0],)))
    # Keep best loss per exact current representation; earlier path otherwise irrelevant.
    best={}
    for st in nxt:
     key0=st[0][0];metric=st[1]/r.br.contents.qs+st[2]/r.br.contents.js
     if key0 not in best or metric<best[key0][0]:best[key0]=(metric,st)
    states=[z[1] for z in best.values()]
   print('k',k,'lineage',key,'order',order,'states',len(states))
  if not states:details.append((key,None,None));continue
  best=min(states,key=lambda z:(z[1]/r.br.contents.qs+z[2]/r.br.contents.js,z[3]));metric=best[1]/r.br.contents.qs+best[2]/r.br.contents.js;maximum=max(maximum,metric);details.append((key,metric,best[3]))
 return all(z[1]is not None for z in details),maximum,details
def main():
 lib=C.CDLL(str(h.DLL));results=[]
 for k in range(7):
  ok,m,d=sweep(lib,k);results.append((k,ok,m,d));print('RESULT',k,ok,m)
 print({'results':[(k,ok,m)for k,ok,m,_ in results],'minimum':next((k for k,ok,_,_ in results if ok),None)})
 return 0
if __name__=='__main__':raise SystemExit(main())
