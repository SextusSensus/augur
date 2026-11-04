"""Construction verifier for ABI191 worker checkpoint export and restore."""
import ctypes as C,hashlib,importlib.util,json,pathlib,subprocess,sys
R=pathlib.Path(__file__).resolve().parents[1];WORKER=R/"build-round527/Release/worldmodel_test_provider_worker.exe"
def load(n,f):
 spec=importlib.util.spec_from_file_location(n,R/"experiments"/f);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
m524=load("r524_wire","524_portable_model_provider_plugin_conformance_harness.py");m523=m524.m523
class Msg(C.Structure):_fields_=[(n,C.c_uint32) for n in ("size","abi","major","minor","type","length","reserved0","reserved1")]+[(n,C.c_uint64) for n in ("session","sequence","request","payload_identity")]+[("sha",C.c_ubyte*32),("payload",C.c_ubyte*256),("leading",C.c_uint64),("trailing",C.c_uint64),("identity",C.c_uint64)]
class InferResult(C.Structure):_fields_=[("output",m523.ProviderOutput),("state_bytes",C.c_uint32),("reserved0",C.c_uint32),("state_sha",C.c_ubyte*32)]
class Wire(C.Structure):_fields_=[("state_bytes",C.c_uint32),("completed_step",C.c_uint32),("sha",C.c_ubyte*32),("state",C.c_ubyte*192)]
LEAD=0x190526A55AA55A01;TRAIL=0x1905265AA55AA502
def message(t,seq,payload=b""):
 q=Msg();q.size=C.sizeof(q);q.abi=190;q.major=1;q.type=t;q.session=52701;q.sequence=seq;q.request=52702;q.length=len(payload);q.leading=LEAD;q.trailing=TRAIL
 if payload:q.payload[:len(payload)]=payload;q.sha[:]=hashlib.sha256(payload).digest()
 return q
def exchange(p,q,expected):
 p.stdin.write(bytes(q));p.stdin.flush();raw=p.stdout.read(C.sizeof(Msg));assert len(raw)==C.sizeof(Msg);z=Msg.from_buffer_copy(raw);payload=bytes(z.payload[:z.length]);assert z.size==C.sizeof(z) and z.abi==190 and z.major==1 and z.type==expected and z.sequence==q.sequence+1 and z.session==q.session and z.leading==LEAD and z.trailing==TRAIL and z.length<=256 and (not payload or hashlib.sha256(payload).digest()==bytes(z.sha));return z,payload
def descriptor():
 d=m524.Descriptor();d.size=C.sizeof(d);d.abi=188;d.proposal=1;d.revision=1;d.available=1;d.immutable=1;d.major=1;d.table_size=C.sizeof(m524.Table);d.state_bytes=64;d.caller_state=1;d.caller_io=1;d.offline=1;d.deterministic=1;d.state_dim=4;d.action_dim=4;d.memory_dim=2;d.numerical=1;d.layout=1;d.descriptor_id=52703;d.binary_identity=52704;d.table_identity=52423;return d
def input_for(index,state,memory):
 x=m523.ProviderInput();x.size=C.sizeof(x);x.state_dim=4;x.memory_dim=2;x.step=index
 for i,v in enumerate(state):x.state[i]=v
 for i,v in enumerate(memory):x.memory[i]=v
 return x
def expected(state,memory):return [0.1*state[k]+0.01*memory[0]+k for k in range(4)],[memory[k]+0.05*state[k] for k in range(2)]
def start():return subprocess.Popen([str(WORKER)],cwd=str(WORKER.parent),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
def main():
 d=descriptor();p=start();exchange(p,message(1,0,bytes(d)),2);x0=input_for(0,[1,2,3,4],[0,0]);z0,b0=exchange(p,message(3,2,bytes(x0)),4);r0=InferResult.from_buffer_copy(b0);a0,m0=expected([1,2,3,4],[0,0]);first=all(abs(r0.output.action[i]-a0[i])<1e-12 for i in range(4)) and all(abs(r0.output.memory[i]-m0[i])<1e-12 for i in range(2));zc,bc=exchange(p,message(7,4),8);checkpoint=Wire.from_buffer_copy(bc);exported=checkpoint.state_bytes==64 and checkpoint.completed_step==1 and hashlib.sha256(bytes(checkpoint.state[:64])).digest()==bytes(checkpoint.sha);exchange(p,message(5,6),6);p.stdin.close();exit0=p.wait(timeout=3)
 p2=start();exchange(p2,message(1,0,bytes(d)),2);exchange(p2,message(9,2,bytes(checkpoint)),10);x1=input_for(1,[2,3,4,5],m0);z1,b1=exchange(p2,message(3,4,bytes(x1)),4);r1=InferResult.from_buffer_copy(b1);a1,m1=expected([2,3,4,5],m0);second=all(abs(r1.output.action[i]-a1[i])<1e-12 for i in range(4)) and all(abs(r1.output.memory[i]-m1[i])<1e-12 for i in range(2));zt,bt=exchange(p2,message(7,6),8);terminal=Wire.from_buffer_copy(bt);restored=terminal.completed_step==2 and bytes(terminal.sha)!=bytes(checkpoint.sha);exchange(p2,message(5,8),6);p2.stdin.close();exit1=p2.wait(timeout=3)
 gates={"first_step_exact":first,"checkpoint_export_authenticated":exported,"fresh_worker_restore_then_second_step_exact":second,"state_progresses_from_restored_checkpoint":restored,"both_workers_exit_cleanly":exit0==exit1==0};report={"round":527,"result":"PASS" if all(gates.values()) else "FAIL","gates":gates,"checkpoint":{"bytes":checkpoint.state_bytes,"completed_step":checkpoint.completed_step,"sha256":bytes(checkpoint.sha).hex().upper()},"terminal":{"completed_step":terminal.completed_step,"sha256":bytes(terminal.sha).hex().upper()},"project_complete":False};(R/"data/round-527-checkpoint-restore-construction.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));return 0 if report["result"]=="PASS" else 1
if __name__=="__main__":sys.exit(main())
