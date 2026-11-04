"""Probe full-lineage affine reconstruction on the Round 368 refined mesh."""
import ctypes as C,importlib.util,pathlib,math
R=pathlib.Path(__file__).resolve().parents[1]
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r370_for_373','370_novel_representation_loss_harness.py')
def reconstruct(lib):
 r,i,k=h.refined(lib);gi=i.gi.contents;ti=gi.ci.contents;red=ti.ri.contents;pi=red.ci.contents.pi.contents;src=[h.h.XSet.from_buffer_copy(red.sets[z]) for z in range(red.ns)]
 groups={}
 for z,x in enumerate(src):
  c=next(pi.cells[j]for j in range(pi.ncell)if pi.cells[j].cell==x.cell);groups.setdefault((x.partition,x.sid,x.contact),[]).append((c.order,z,c))
 for seq in groups.values():
  seq.sort();_,z0,c0=seq[0];x0=src[z0]
  # Zero-amplitude fixture placeholders carry no uncertainty or correlation.
  nz=[j for j in range(x0.ng)if x0.gq[j]!=0 or x0.gj[j]!=0]
  if not nz:nz=[0]
  ids=[x0.gids[j] for j in nz];gq=[x0.gq[j] for j in nz];gj=[x0.gj[j] for j in nz];x0.ng=len(ids)
  for j in range(8):x0.gids[j]=ids[j]if j<len(ids)else 0;x0.gq[j]=gq[j]if j<len(gq)else 0;x0.gj[j]=gj[j]if j<len(gj)else 0
  for pos in range(1,len(seq)):
   _,pz,pc=seq[pos-1];_,cz,cc=seq[pos];prev=src[pz];cur=src[cz];w=pc.end-pc.start
   # A predecessor's pure J remainder becomes correlated after propagation. A
   # destination may not reuse that ID for its own pure-axis remainder role.
   prior_ids={prev.gids[j] for j in range(prev.ng)}
   used={x.gids[j] for x in src for j in range(x.ng)}|{x.rqid for x in src}|{x.rjid for x in src}
   if cur.rqid in prior_ids or cur.rjid in prior_ids:
    seed=990000000+cur.cell%1000000
    while seed in used:seed+=1
    cur.rqid=seed;used.add(seed);seed+=1
    while seed in used:seed+=1
    cur.rjid=seed
   ids=[];gq=[];gj=[]
   for j in range(prev.ng):
    qv=prev.gq[j]+w*prev.gj[j];jv=prev.gj[j]
    if qv!=0 or jv!=0:ids.append(prev.gids[j]);gq.append(qv);gj.append(jv)
   if prev.kr>0:ids.append(prev.kgid);gq.append(.5*w*w*prev.kr);gj.append(w*prev.kr)
   assert len(ids)<=8
   cur.ng=len(ids);cur.cq=prev.cq+w*prev.cj+.5*w*w*prev.kc;cur.cj=prev.cj+w*prev.kc
   for j in range(8):cur.gids[j]=ids[j]if j<len(ids)else 0;cur.gq[j]=gq[j]if j<len(gq)else 0;cur.gj[j]=gj[j]if j<len(gj)else 0
   # Widen with fresh reserved slack only if independent cell bounds require it.
   qr=sum(abs(cur.gq[j])for j in range(cur.ng));jr=sum(abs(cur.gj[j])for j in range(cur.ng));dq=max(cur.cq-cc.qlo,cc.qhi-cur.cq)-qr;dj=max(cur.cj-cc.jlo,cc.jhi-cur.cj)-jr
   for amount,gid,qaxis in ((max(0,dq),cur.rqid,True),(max(0,dj),cur.rjid,False)):
    if amount>0:
     hit=next((j for j in range(cur.ng)if cur.gids[j]==gid),None)
     if hit is None:
      if cur.ng>=8:
       merge=next((z for z in range(cur.ng)if (cur.gj[z]==0 if qaxis else cur.gq[z]==0) and (cur.gq[z]>=0 if qaxis else cur.gj[z]>=0)),None)
       if merge is None:raise RuntimeError(f'capacity cell={cur.cell} order={cc.order} required={cur.ng+1} axis={"q" if qaxis else "j"} amount={amount:.17g}')
       hit=merge
       if qaxis:cur.rqid=cur.gids[hit]
       else:cur.rjid=cur.gids[hit]
      else:
       hit=cur.ng;cur.ng+=1;cur.gids[hit]=gid;cur.gq[hit]=0;cur.gj[hit]=0
     if qaxis:cur.gq[hit]+=math.nextafter(amount,math.inf)
     else:cur.gj[hit]+=math.nextafter(amount,math.inf)
   assert cur.ng<=8
 X=(h.h.XSet*len(src))(*src);red.sets=X
 audit=[]
 for x in src:
  c=next(pi.cells[j]for j in range(pi.ncell)if pi.cells[j].cell==x.cell);ids=list(x.gids[:x.ng]);rq=sum(abs(x.gq[j])for j in range(x.ng));rj=sum(abs(x.gj[j])for j in range(x.ng));audit.append((c.order,x.cell,x.ng,len(ids)==len(set(ids)),x.cq-rq<=c.qlo<=c.qhi<=x.cq+rq,x.cj-rj<=c.jlo<=c.jhi<=x.cj+rj,[(x.gids[j],x.gq[j],x.gj[j])for j in range(x.ng)if x.gids[j]in(x.rqid,x.rjid)]))
 # Rebuild ABI34-ABI36 using unmodified requests.
 rf=lib.wm_reduce_joint_residual_generators;rf.restype=C.c_uint32;rv=h.h.h.h.h.h.call(rf,r.gr.contents.cr.contents.rr.contents,red);rc=h.h.h.h.h.h.Cert.from_buffer_copy(rv[1]);ti.cert=C.pointer(rc)
 cf=lib.wm_validate_reduced_transition_containment;cf.restype=C.c_uint32;cv=h.h.h.h.h.call(cf,r.gr.contents.cr.contents,ti);cc=h.h.h.h.h.Cert.from_buffer_copy(cv[1]);gi.cert=C.pointer(cc)
 gf=lib.wm_measure_multistep_uncertainty_growth;gf.restype=C.c_uint32;gv=h.h.h.h.call(gf,r.gr.contents,gi)
 gc=h.h.h.h.Cert.from_buffer_copy(gv[1]) if gv[0]==0 else None
 return r,i,(X,rv,cv,gv,cc,audit,gc)
def main():
 lib=C.CDLL(str(h.DLL));r,i,k=reconstruct(lib);rv,cv,gv=k[1:4];cc=k[4];audit=k[5]
 gc=k[6];report={'abi34_rc':rv[0],'abi35_rc':cv[0],'abi36_rc':gv[0],'source_audit':audit}
 if gc is not None:report.update({'prefixes':gc.np,'usable':sum(z.usable for z in gc.prefixes[:gc.np]),'maximum':max(z.metric for z in gc.prefixes[:gc.np])})
 if cv[0]==0:report.update({'transitions':cc.nt,'certified':sum(z.certified for z in cc.transitions[:cc.nt]),'details':[(z.fromset,z.toset,z.certified,z.matched,z.unmatched,z.rq,z.rj,z.bq,z.bj)for z in cc.transitions[:cc.nt]]})
 print(report)
 return 0
if __name__=='__main__':raise SystemExit(main())
