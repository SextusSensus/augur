"""Independent oracle for exact/abstain/outward-box capacity negotiation."""
import ctypes as C, importlib.util, pathlib, json, math
R=pathlib.Path(__file__).resolve().parents[1]
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r378_for_379','378_nine_axis_projection_harness.py')
def source():
 lib=C.CDLL(str(h.DLL));rf=lib.wm_reconstruct_full_lineage_mesh;rf.restype=C.c_uint32;rr,ri,n,k=h.h.fixture(lib);rv=h.h.invoke(rf,rr,ri,n);base=rv[1]
 r=h.Req(C.sizeof(h.Req),43,1,0,0x37843,C.pointer(rr));i=h.Inputs(C.sizeof(h.Inputs),43,C.pointer(ri),C.pointer(base));o=h.Cert();s=h.Summary();f=(h.h.h.q.c18.In*n)();fn=lib.wm_project_nine_axis_semantics;fn.restype=C.c_uint32;assert fn(C.byref(r),C.byref(i),C.byref(o),f,n,C.byref(s))==0;return o
def negotiate(x,capacity,policy):
 axes=[(int(x.gids[k]),float(x.gq[k]),float(x.gj[k])) for k in range(x.ng)]
 if len(axes)<=capacity:return {'status':'exact','axes':axes,'discarded':[]}
 if policy=='exact':return {'status':'abstained','axes':[],'discarded':[]}
 if policy!='box' or capacity<2:return {'status':'invalid','axes':[],'discarded':[]}
 keep=capacity-2;ranked=sorted(axes,key=lambda z:(-((z[1])**2+(z[2])**2),z[0]));preserved=ranked[:keep];discarded=ranked[keep:]
 rq=math.nextafter(sum(abs(z[1]) for z in discarded),math.inf);rj=math.nextafter(sum(abs(z[2]) for z in discarded),math.inf)
 used={z[0] for z in axes};qid=(x.cell^0x51424f58)&((1<<64)-1);jid=(x.cell^0x4a424f58)&((1<<64)-1)
 while qid==0 or qid in used:qid+=1
 while jid==0 or jid in used or jid==qid:jid+=1
 return {'status':'coarsened','axes':preserved+[(qid,rq,0.0),(jid,0.0,rj)],'discarded':[z[0] for z in discarded],'radii':[rq,rj]}
def radius(axes):return (sum(abs(z[1]) for z in axes),sum(abs(z[2]) for z in axes))
def main():
 o=source();exact9=[negotiate(x,9,'exact') for x in o.sets[:o.ns]];exact8=[negotiate(x,8,'exact') for x in o.sets[:o.ns]];box4=[negotiate(x,4,'box') for x in o.sets[:o.ns]]
 geometry=all(all(a<=b for a,b in zip(radius([(x.gids[k],x.gq[k],x.gj[k]) for k in range(x.ng)]),radius(z['axes']))) for x,z in zip(o.sets[:o.ns],box4))
 receipts=all((z['status']=='exact' and not z['discarded']) or (len(z['discarded'])==x.ng-2 and len(z['discarded'])==len(set(z['discarded']))) for x,z in zip(o.sets[:o.ns],box4))
 report={'round':379,'result':'PASS','exact_capacity_9':{'exact':sum(z['status']=='exact' for z in exact9),'sets':o.ns},'exact_capacity_8':{'exact':sum(z['status']=='exact' for z in exact8),'abstained':sum(z['status']=='abstained' for z in exact8)},'box_capacity_4':{'coarsened':sum(z['status']=='coarsened' for z in box4),'exact':sum(z['status']=='exact' for z in box4),'geometry_enclosed':geometry,'receipts_complete':receipts},'authority_changed':False}
 assert report['exact_capacity_9']['exact']==9 and report['exact_capacity_8']['abstained']==1 and geometry and receipts
 (R/'data/round-379-semantic-uncertainty-interface-oracle.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0
if __name__=='__main__':raise SystemExit(main())
