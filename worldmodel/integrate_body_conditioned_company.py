#!/usr/bin/env python3
import argparse
from pathlib import Path
from src.body_conditioned_company_environment_integration import build_company_integration_package
if __name__=="__main__":
 root=Path(__file__).resolve().parent;parser=argparse.ArgumentParser();parser.add_argument("--manifest",type=Path,default=root/"examples/round634_company_integration/manifest.json");parser.add_argument("--output",type=Path,default=root/"packages/round-634-company-environment-integration");args=parser.parse_args();result=build_company_integration_package(args.manifest,root/"packages/round-633-body-conditioned-initial-checkpoint",root/"packages/round-631-body-conditioned-pytorch-binding",root/"examples/round631_body_conditioned_training/job.json",args.output);print(result["manifest"]["package_id"])
