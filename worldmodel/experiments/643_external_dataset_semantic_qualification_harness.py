from __future__ import annotations

import copy
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.body_conditioned_causal_episode_manifest import canonical
from src.external_dataset_semantic_qualification import DatasetQualificationError, qualify_dataset
from src.external_training_campaign_readiness import AUTH_PHRASE, compile_campaign


def dataset_fixture() -> dict:
    base = json.loads((ROOT / "examples/round639_revision_batch/batch.json").read_text(encoding="utf-8"))
    groups = []
    for index, role in enumerate(("train", "validation", "calibration", "test")):
        group = copy.deepcopy(base["causal_groups"][index % 2]); prefix = f"external-{role}"
        group.update({"causal_group_id": prefix + "-group", "episode_id": prefix + "-episode", "environment_id": prefix + "-environment", "session_id": prefix + "-session", "source_id": prefix + "-source", "lifecycle_role": role})
        groups.append(group)
    return {"schema": "worldmodel.external-causal-trajectory-dataset.v1", "dataset_id": "external-candidate-unverified", "source": {"provider": "external-company", "license": "owner-license-v1", "collected_at_utc": "2026-08-19T10:00:00Z", "source_id": "external-source-root"}, "units": base["units"], "horizon_steps": base["horizon_steps"], "step_seconds": base["step_seconds"], "state_components": base["state_components"], "action_width": base["action_width"], "causal_groups": groups, "authority": {"declared_external": True, "repository_fixture": False, "training_executed": False, "hardware_dispatch_permitted": False, "deployment_approved": False, "physical_execution_authorized": False}}


def expect_reject(campaign: Path, qualification: Path) -> bool:
    try: qualify_dataset(campaign, qualification)
    except (DatasetQualificationError, OSError, ValueError): return True
    return False


def main() -> int:
    results: list[tuple[str, bool]] = []
    check = lambda name, passed: results.append((name, bool(passed)))
    with tempfile.TemporaryDirectory(prefix="wm643-g2-") as td:
        root = Path(td); dataset_path = root / "dataset.json"; dataset_path.write_bytes(canonical(dataset_fixture()))
        license_path = root / "LICENSE.txt"; license_path.write_text("owner-license-v1\n", encoding="utf-8")
        embodiment_path = root / "embodiments.json"; embodiment_path.write_bytes(canonical({"schema": "worldmodel.external-embodiment-set.v1", "coordinate_frame_id": "world-rh-z-up", "embodiment_ids": ["reference-arm-v1", "reference-mobile-v1"]}))
        campaign = json.loads((ROOT / "examples/round643_external_campaign/campaign.json").read_text(encoding="utf-8"))
        campaign.update({"campaign_id": "external-campaign-gate2", "campaign_owner": "external-company", "independent_evaluation_owner": "independent-lab"})
        campaign["dataset"].update({"path": "dataset.json", "sha256": hashlib.sha256(dataset_path.read_bytes()).hexdigest(), "bytes": dataset_path.stat().st_size, "declared_external": True, "license": "owner-license-v1", "provenance_statement": "external owner collection declaration"})
        campaign["authorization"].update({"requested_by": "external-company", "accepted_at_utc": "2026-08-19T12:00:00Z", "phrase": AUTH_PHRASE, "permit_optimizer_steps": True, "permit_checkpoint_writes": True, "permit_blind_test": True})
        campaign_path = root / "campaign.json"; campaign_path.write_bytes(canonical(campaign)); readiness = compile_campaign(campaign_path)
        qualification = json.loads((ROOT / "examples/round643_external_campaign/dataset-qualification.json").read_text(encoding="utf-8"))
        qualification.update({"campaign_readiness_receipt_id": readiness["readiness_receipt_id"]})
        qualification["dataset"].update({"path": "dataset.json", "sha256": campaign["dataset"]["sha256"], "bytes": campaign["dataset"]["bytes"]})
        qualification["provenance"].update({"provider": "external-company", "source_id": "external-source-root", "collection_method": "instrumented paired interventions", "collected_start_utc": "2026-08-19T09:00:00Z", "collected_end_utc": "2026-08-19T11:00:00Z", "license_identifier": "owner-license-v1", "license_evidence_path": "LICENSE.txt", "license_evidence_sha256": hashlib.sha256(license_path.read_bytes()).hexdigest(), "consent_or_legal_basis": "owner warrants collection and training rights"})
        qualification["semantics"].update({"coordinate_frame_id": "world-rh-z-up", "embodiment_manifest_path": "embodiments.json", "embodiment_manifest_sha256": hashlib.sha256(embodiment_path.read_bytes()).hexdigest()})
        qualification["custody"].update({"training_owner": "external-company", "independent_evaluation_owner": "independent-lab", "blind_test_custodian": "independent-lab"})
        qualification_path = root / "qualification.json"; qualification_path.write_bytes(canonical(qualification))
        record = qualify_dataset(campaign_path, qualification_path)
        check("unverified_handoff_qualification", record["status"] == "qualified_for_external_execution_handoff_unverified")
        check("four_role_coverage", record["role_counts"] == {"train": 1, "validation": 1, "calibration": 1, "test": 1})
        check("five_key_role_isolation", len(record["role_isolation_keys"]) == 5)
        check("si_units_and_components", record["units"]["position"] == "m" and len(record["state_components"]) == 6)
        check("frame_and_embodiments_bound", record["coordinate_frame_id"] == "world-rh-z-up" and record["embodiment_ids"] == ["reference-arm-v1", "reference-mobile-v1"])
        check("support_artifacts_bound", record["license_evidence_sha256"] == qualification["provenance"]["license_evidence_sha256"] and record["embodiment_manifest_sha256"] == qualification["semantics"]["embodiment_manifest_sha256"])
        check("zero_execution", record["optimizer_steps"] == record["checkpoint_writes"] == record["blind_test_targets_opened"] == 0)
        check("no_evidence_promotion", not record["authentic_external_evidence_accepted"] and not record["hardware_dispatch_performed"])
        check("deterministic_receipt", qualify_dataset(campaign_path, qualification_path)["qualification_id"] == record["qualification_id"])
        cli_output = root / "qualification-output.json"
        completed = subprocess.run([sys.executable, str(ROOT / "qualify_external_training_dataset.py"), "--campaign", str(campaign_path), "--qualification", str(qualification_path), "--output", str(cli_output)], cwd=root, capture_output=True, text=True)
        check("cli_relocation", completed.returncode == 0 and json.loads(cli_output.read_text())["qualification_id"] == record["qualification_id"])
        for name, mutation in (
            ("lineage_substitution_rejected", lambda q: q.update({"campaign_readiness_receipt_id": "0" * 64})),
            ("license_substitution_rejected", lambda q: q["provenance"].update({"license_evidence_sha256": "0" * 64})),
            ("embodiment_substitution_rejected", lambda q: q["semantics"].update({"embodiment_manifest_sha256": "0" * 64})),
            ("frame_substitution_rejected", lambda q: q["semantics"].update({"frame_convention": "left-handed"})),
            ("custody_collapse_rejected", lambda q: q["custody"].update({"independent_evaluation_owner": "external-company"})),
            ("dataset_path_escape_rejected", lambda q: q["dataset"].update({"path": "../dataset.json"})),
        ):
            attacked = copy.deepcopy(qualification); mutation(attacked); qualification_path.write_bytes(canonical(attacked)); check(name, expect_reject(campaign_path, qualification_path))
        passed = sum(value for _, value in results)
        evidence = {"schema": "worldmodel.round643.external-dataset-semantic-qualification-evidence.v1", "round": 643, "gate": 2, "status": "pass" if passed == 16 else "fail", "checks": [{"name": name, "passed": value} for name, value in results], "checks_passed": passed, "checks_total": 16, "qualification_id": record["qualification_id"], "campaign_readiness_receipt_id": record["campaign_readiness_receipt_id"], "repository_training_executed": False, "authentic_external_evidence_accepted": False, "hardware_dispatch_performed": False, "physical_execution_authorized": False}
        evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
        (ROOT / "data/round-643-external-dataset-semantic-qualification-evidence.json").write_bytes(canonical(evidence))
        if passed != 16: raise AssertionError(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__": raise SystemExit(main())
