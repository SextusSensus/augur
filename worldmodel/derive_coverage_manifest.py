"""Stream accepted records and generate an onboarding-compatible manifest."""
from __future__ import annotations
import argparse, hashlib, json
from pathlib import Path
from src.streaming_coverage import dataset_manifest, derive_coverage, sha

ROOT=Path(__file__).resolve().parent; DEFAULT=ROOT/"configs"/"round152_streaming_coverage_manifest.json"
def main():
 p=argparse.ArgumentParser();p.add_argument("--config",type=Path,default=DEFAULT);p.add_argument("--output",type=Path);a=p.parse_args();config_path=a.config.resolve();c=json.loads(config_path.read_text())
 paths={k:(config_path.parent/c[k]["path"]).resolve() for k in ("round144_population","round145_manifest","round149_population")}
 hashes={k:sha(v) for k,v in paths.items()}
 for k,v in hashes.items():
  if v!=c[k]["sha256"]:raise RuntimeError(f"lineage mismatch: {k}")
 coverage=derive_coverage(paths["round144_population"],paths["round145_manifest"],paths["round149_population"],c["maximum_parser_buffer_bytes"])
 manifest=dataset_manifest(c["dataset_identity"],coverage,hashes);out=a.output.resolve() if a.output else (config_path.parent/c["outputs"]["manifest"]).resolve();out.write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
 print(json.dumps({"output":str(out),"sha256":hashlib.sha256(out.read_bytes()).hexdigest(),"coverage":coverage},indent=2,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
