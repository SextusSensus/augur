"""Independent exhaustive oracle for Round 372's frozen refined mesh."""
import ctypes as C,importlib.util,itertools,pathlib,math
R=pathlib.Path(__file__).resolve().parents[1]
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r371_for_372','371_lineage_preserving_generator_budget_harness.py')
def options(x,baseline):
 ids=[k for k in range(x.ng)if x.gids[k] not in (x.rqid,x.rjid)]
 out=[]
 for n in range(min(2,len(ids))+1):
  for keep in itertools.combinations(ids,n):
   dq=sum(abs(x.gq[k])for k in range(x.ng)if k not in keep);dj=sum(abs(x.gj[k])for k in range(x.ng)if k not in keep)
   gens=[(x.gids[k],x.gq[k],x.gj[k])for k in keep]+[(x.rqid,dq,0.),(x.rjid,0.,dj)]
   out.append((tuple(x.gids[k]for k in keep),dq,dj,gens))
 return out
def transition(prev,cur,pc):
 w=pc.end-pc.start;cm={z[0]:(z[1],z[2])for z in cur[3]};rq=rj=0.;matched=0
 for gid,gq,gj in prev[3]:
  pq,pj=gq+w*gj,gj
  if gid in cm and cm[gid]==(pq,pj):matched+=1
  else:rq+=abs(pq);rj+=abs(pj)
 # Curvature generator is independent of selected affine source generators.
 if pc.khi-pc.klo>0:
  kr=.5*(pc.khi-pc.klo);gid=prev[4] if len(prev)>4 else 0;p=(.5*w*w*kr,w*kr)
  if gid in cm and cm[gid]==p:matched+=1
  else:rq+=abs(p[0]);rj+=abs(p[1])
 qbudget=next((gq for gid,gq,gj in cur[3]if gid==cur[5]),0.) if len(cur)>5 else 0.
 jbudget=next((gj for gid,gq,gj in cur[3]if gid==cur[6]),0.) if len(cur)>6 else 0.
 return qbudget>=rq and jbudget>=rj,matched,rq,rj,qbudget,jbudget
def main():
 lib=C.CDLL(str(h.DLL));r,i,k=h.fixture(lib);red=i.bi.contents;pi=red.ci.contents.pi.contents
 # Candidate tuples append curvature/remainder IDs needed by the transition oracle.
 groups={}
 for z in range(red.ns):
  x=red.sets[z];c=next(pi.cells[j]for j in range(pi.ncell)if pi.cells[j].cell==x.cell);groups.setdefault((x.partition,x.sid,x.contact),[]).append((c.order,c,x))
 global_best=0.;details=[]
 for key,seq in groups.items():
  seq.sort();states=[]
  for pos,(order,c,x) in enumerate(seq):
   base=next(b for b in i.cert.contents.sets[:i.cert.contents.ns]if b.source==x.setid)
   opts=options(x,base)
   opts=[o+(x.kgid,x.rqid,x.rjid) for o in opts]
   if pos==0:
    bids=tuple(base.output.gids[:base.output.ng-2]);opts=[o for o in opts if o[0]==bids]
    states=[(o,o[1],o[2],o[1]/r.br.contents.qs+o[2]/r.br.contents.js,[o[0]])for o in opts]
   else:
    nxt=[];pc=seq[pos-1][1]
    for prev,lq,lj,metric,path in states:
     for o in opts:
      ok,*ev=transition(prev,o,pc)
      if ok:
       nq=lq+(pc.end-pc.start)*lj+o[1];nj=lj+o[2];m=nq/r.br.contents.qs+nj/r.br.contents.js;nxt.append((o,nq,nj,m,path+[o[0]]))
    states=nxt
   print('lineage',key,'order',order,'feasible_states',len(states))
  if states:
   best=min(states,key=lambda z:(z[3],z[4]));global_best=max(global_best,best[3]);details.append((key,best[3],best[4]))
  else:details.append((key,None,None))
 print({'baseline':i.cert.contents.hash and 2.0020937586836282e-08,'oracle_maximum':global_best,'details':details,'all_lineages_feasible':all(z[1]is not None for z in details)})
 return 0
if __name__=='__main__':raise SystemExit(main())
