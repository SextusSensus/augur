"""Round 201 experimental training-package lifecycle Gauntlet."""
import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.contracts import ContractValidationError
from src.experimental_training_package import ARTIFACT_ROLES, authorize_package, build_package, dry_run, execute_training
from src.sealed_evaluation import canonical


def reject(call):
    try:
        call()
        return False
    except (ContractValidationError, ValueError, TypeError, KeyError, ZeroDivisionError):
        return True


def main():
    artifacts = {
        "known_contexts": "data/round-198-known-source-contexts.json",
        "novelty_contexts": "data/round-198-novelty-candidate-contexts.json",
        "sealed_integration_evaluation": "data/round-199-sealed-integration-evaluation-records.json",
        "old_retention_evaluation": "data/round-200-old-retention-records.json",
        "interface_probes": "data/round-200-interface-probes.json",
        "reference_selection": "data/round-194-topology-stability-selection.json",
        "novelty_report": "data/round-198-physical-novelty-report.json",
        "integration_proposal": "data/round-199-novelty-integration-proposal.json",
        "integration_evaluation": "data/round-199-novelty-integration-evaluation.json",
        "interface_audit": "data/round-200-interface-forgetting-report.json",
        "training_entrypoint": "src/trainable_dynamics_plugin.py",
    }
    builder = {"entity_id": "team-package", "role": "experimental_training_package_builder"}
    authorizer = {"entity_id": "team-training-review", "role": "independent_experimental_training_authorizer"}
    operator = {"entity_id": "external-operator", "role": "experimental_training_operator"}
    package = build_package("recipes/novelty_integration_experiment_v1.json", artifacts, builder)
    authorization = authorize_package(package, authorizer)
    environment = {"python_version": "3.11", "platform": "linux-x86_64", "accelerator": "single-gpu", "available_memory_gb": 24, "output_directory_empty": True, "network_enabled": False}
    dry = dry_run(package, authorization, environment, operator)
    gates = []
    gates.append(("all_actual_artifacts_content_bound", set(package["artifacts"]) == ARTIFACT_ROLES and all(value["bytes"] > 0 and len(value["sha256"]) == 64 for value in package["artifacts"].values())))
    recipe = package["recipe"]["content"]
    gates.append(("reproducible_recipe_frozen", recipe["random_seeds"] == [201, 202, 203] and recipe["deterministic_algorithms"] and recipe["training_enabled_by_default"] is False and recipe["network_required"] is False))
    gates.append(("old_novel_interface_sampling_contract", recipe["sampling"] == {"old_support_fraction": 0.75, "novel_support_fraction": 0.25, "interface_training_fraction": 0.0} and recipe["interface_policy"].startswith("abstain")))
    gates.append(("mandatory_post_training_audits", set(recipe["mandatory_post_training_audits"]) == {"sealed_novelty_integration", "interface_catastrophic_forgetting", "rollback_qualification"}))
    gates.append(("builder_authorizer_operator_separated", len({builder["entity_id"], authorizer["entity_id"], operator["entity_id"]}) == 3 and authorization["operator_may_initiate_training"]))
    gates.append(("compatible_dry_run_ready", dry["artifacts_verified"] and dry["environment_compatible"] and dry["ready_for_operator_initiated_training"]))
    insufficient = dict(environment); insufficient["available_memory_gb"] = 8
    networked = dict(environment); networked["network_enabled"] = True
    gates.append(("resource_and_network_incompatibility_block", not dry_run(package, authorization, insufficient, operator)["ready_for_operator_initiated_training"] and not dry_run(package, authorization, networked, operator)["ready_for_operator_initiated_training"]))
    extra = dict(artifacts); extra["unexpected"] = "README.md"
    tampered = copy.deepcopy(package); tampered["artifacts"]["known_contexts"]["sha256"] = "0" * 64
    attacks = [reject(lambda: build_package("recipes/novelty_integration_experiment_v1.json", extra, builder)), reject(lambda: build_package("recipes/novelty_integration_experiment_v1.json", {**artifacts, "known_contexts": "../README.md"}, builder)), reject(lambda: authorize_package(tampered, authorizer)), reject(lambda: authorize_package(package, {"entity_id": "team-package", "role": "independent_experimental_training_authorizer"})), reject(lambda: dry_run(package, authorization, environment, {"entity_id": "team-training-review", "role": "experimental_training_operator"}))]
    gates.append(("escape_extra_tamper_and_self_authority_refused", all(attacks)))
    gates.append(("deterministic_package_authorization_and_dry_run", package == build_package("recipes/novelty_integration_experiment_v1.json", artifacts, builder) and authorization == authorize_package(package, authorizer) and dry == dry_run(package, authorization, environment, operator)))
    gates.append(("zero_training_and_no_physical_authority", package["status"]["training_calls"] == 0 and not authorization["training_started"] and dry["training_calls"] == 0 and not dry["command_generated"] and reject(lambda: execute_training(package, authorization, dry)) and not dry["runtime_active"] and not dry["hardware_approved"]))
    evidence = {"round": 201, "title": "Authorized experimental training package", "result": "PASS" if all(value for _, value in gates) else "FAIL", "gates": [{"name": name, "pass": value} for name, value in gates], "summary": {"gates_passed": sum(value for _, value in gates), "gates_total": len(gates), "artifact_roles": len(package["artifacts"]), "random_seeds": len(recipe["random_seeds"]), "mandatory_post_training_audits": len(recipe["mandatory_post_training_audits"]), "package_id": package["package_id"], "authorization_id": authorization["authorization_id"], "dry_run_id": dry["dry_run_id"], "ready_for_operator_initiated_training": dry["ready_for_operator_initiated_training"], "training_enabled_by_default": False, "training_calls": 0, "command_generated": False, "runtime_active": False, "hardware_approved": False, "project_complete": False}, "claims": {"demonstrated": "Content-bound reproducible novelty-training package, three-role authorization separation, environment/resource dry run, and self-service operator handoff with training disabled by default.", "not_demonstrated": "Any training run, learned checkpoint, post-training metric, physical validity, runtime activation, simulation eligibility, hardware approval, or deployment authority."}}
    (ROOT / "data" / "round-201-experimental-training-package.json").write_bytes(canonical(package))
    (ROOT / "data" / "round-201-experimental-training-authorization.json").write_bytes(canonical(authorization))
    (ROOT / "data" / "round-201-experimental-training-dry-run.json").write_bytes(canonical(dry))
    (ROOT / "data" / "round-201-authorized-experimental-training-package.json").write_bytes(canonical(evidence))
    print(json.dumps(evidence, indent=2, sort_keys=True))
    return 0 if evidence["result"] == "PASS" else 1


if __name__ == "__main__": raise SystemExit(main())
