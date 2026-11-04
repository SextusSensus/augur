#!/usr/bin/env python3
from pathlib import Path
from src.body_conditioned_environment_graph_adapter import build_graph_adapter_package
if __name__=="__main__":
 r=Path(__file__).resolve().parent;x=build_graph_adapter_package(r/"packages/round-634-environment-memory/final-state.json",r/"examples/round634_graph_adapter/adapter.json",r/"packages/round-634-body-conditioned-environment-graph");print(x["manifest"]["canonical_tensor_sha256"])
