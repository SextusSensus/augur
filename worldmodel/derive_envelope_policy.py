"""Derive exact out-of-envelope strata without changing records."""
import argparse,hashlib,json
from pathlib import Path
from src.envelope_policy import derive
from src.streaming_coverage import sha
ROOT=Path(__file__).resolve().parent;DEFAULT=ROOT/"configs"/"round153_out_of_envelope_data_policy.json"
def main():
 p=argparse.ArgumentParser();p.add_argument("--config",type=Path,default=DEFAULT);p.add_argument("--output",type=Path);a=p.parse_args();cp=a.config.resolve();c=json.loads(cp.read_text());paths={k:(cp.parent/c[k]["path"]).resolve()for k in("round144_population","round145_manifest","round149_population","round152_manifest","embodiment_manifest")}
 for k,v in paths.items():
  if sha(v)!=c[k]["sha256"]:raise RuntimeError(f"lineage mismatch: {k}")
 result=derive(paths["round144_population"],paths["round145_manifest"],paths["round149_population"],c["policy"]);result["lineage"]={k:sha(v)for k,v in paths.items()};out=a.output.resolve()if a.output else(cp.parent/c["outputs"]["manifest"]).resolve();out.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n");print(json.dumps({"output":str(out),"sha256":hashlib.sha256(out.read_bytes()).hexdigest(),"counts":result["counts"],"maxima":result["maxima"]},indent=2,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
