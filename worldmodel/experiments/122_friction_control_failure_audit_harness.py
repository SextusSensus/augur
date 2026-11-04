"""Round 122: immutable record-level diagnosis of the Round 121 failure."""
from __future__ import annotations

from collections import defaultdict
import hashlib, json, subprocess, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs" / "round122_friction_control_failure_audit.json"


def load(path): return json.loads(path.read_text(encoding="utf-8"))
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def canonical(value): return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def key(row): return (row["context_id"], tuple(row["goal"]))


def stats(pairs):
    deltas = [a["cost"] - b["cost"] for a, b in pairs]
    return {
        "pairs": len(pairs),
        "calibrated_mean_cost": float(np.mean([a["cost"] for a, _ in pairs])),
        "fixed_mean_cost": float(np.mean([b["cost"] for _, b in pairs])),
        "calibrated_minus_fixed": float(np.mean(deltas)),
        "calibrated_win_rate": float(np.mean([value < 0 for value in deltas])),
    }


def stratum(rows, label):
    grouped = defaultdict(list)
    for a, b in rows:
        if label == "friction": value = f'{a["friction"]:.2f}'
        elif label == "goal": value = json.dumps(a["goal"], separators=(",", ":"))
        elif label == "velocity": value = json.dumps(a["initial_velocity_m_s"], separators=(",", ":"))
        elif label == "friction_goal": value = f'{a["friction"]:.2f}|{json.dumps(a["goal"], separators=(",", ":"))}'
        else: raise ValueError(label)
        grouped[value].append((a, b))
    return {name: stats(values) for name, values in sorted(grouped.items())}


def switching(rows):
    def features(row):
        ids = row["sequence_ids"]
        return len(ids), len(set(ids)), sum(x != y for x, y in zip(ids, ids[1:])), len(set(row["actions"]))
    groups = {"wins": [], "losses_or_ties": []}
    for a, b in rows:
        groups["wins" if a["cost"] < b["cost"] else "losses_or_ties"].append(features(a))
    result = {}
    for name, values in groups.items():
        result[name] = {"episodes": len(values), "mean_replans": float(np.mean([x[0] for x in values])) if values else 0.0, "mean_unique_programs": float(np.mean([x[1] for x in values])) if values else 0.0, "mean_switches": float(np.mean([x[2] for x in values])) if values else 0.0, "mean_executed_action_diversity": float(np.mean([x[3] for x in values])) if values else 0.0}
    return result


def compute():
    c = load(CONFIG); source = (CONFIG.parent / c["round121_evidence"]).resolve(); evidence = load(source)
    paired, aggregates = {}, {}
    for partition in c["partitions"]:
        records = evidence["records"][partition]
        calibrated = {key(row): row for row in records if row["policy"] == "calibrated"}
        fixed = {key(row): row for row in records if row["policy"] == "fixed"}
        if set(calibrated) != set(fixed): raise ValueError("paired episode keys differ")
        rows = [(calibrated[item], fixed[item]) for item in sorted(calibrated)]
        paired[partition] = rows
        aggregates[partition] = {"overall": stats(rows), "by_friction": stratum(rows, "friction"), "by_goal": stratum(rows, "goal"), "by_velocity": stratum(rows, "velocity"), "by_friction_goal": stratum(rows, "friction_goal"), "switching": switching(rows)}
    friction_rows = paired["friction_external"] + paired["joint_external"]
    source_fixed = aggregates["source"]["overall"]["fixed_mean_cost"]
    external_fixed = float(np.mean([b["cost"] for _, b in friction_rows]))
    source_calibrated = aggregates["source"]["overall"]["calibrated_mean_cost"]
    external_calibrated = float(np.mean([a["cost"] for a, _ in friction_rows]))
    interpretation = {
        "fixed_friction_improvement": 1 - external_fixed / source_fixed,
        "calibrated_friction_change": external_calibrated / source_calibrated - 1,
        "priority": "matched_same_model_fixed_vs_replanning" if external_fixed < source_fixed and abs(external_calibrated / source_calibrated - 1) < 0.15 else "prediction_or_interaction_diagnostic",
    }
    return {"lineage": {"round121_evidence_sha256": sha(source)}, "selected_prefix": evidence["selection"]["selected_prefix"], "aggregates": aggregates, "interpretation": interpretation}


def child(): print(hashlib.sha256(canonical(compute())).hexdigest()); return 0


def main():
    c = load(CONFIG); source = (CONFIG.parent / c["round121_evidence"]).resolve(); before = sha(source); core = compute(); digest = hashlib.sha256(canonical(core)).hexdigest()
    remote = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--digest"], cwd=ROOT, text=True, capture_output=True, check=True, timeout=120).stdout.strip().splitlines()[-1]
    round121 = load(source)
    reconciles = all(abs(core["aggregates"][p]["overall"][f"{policy}_mean_cost"] - round121["results"][p][policy]["mean_cost"]) < 1e-12 for p in c["partitions"] for policy in c["policies"])
    total = sum(core["aggregates"][p]["overall"]["pairs"] for p in c["partitions"])
    gates = {"exact_lineage": before == c["expected_round121_evidence_sha256"] == core["lineage"]["round121_evidence_sha256"] == sha(source), "exact_rejected_input": round121["passed"] is False and round121["gates"]["all_external_realized_improvement"] is False, "exact_selected_policy": core["selected_prefix"] == c["expected_selected_prefix"], "exact_pairing_population": total == 1536, "exact_aggregate_reconciliation": reconciles, "complete_frozen_stratification": all(all(core["aggregates"][p][name] for name in ("by_friction", "by_goal", "by_velocity", "by_friction_goal")) for p in c["partitions"]), "exact_switch_accounting": all(sum(v["episodes"] for v in core["aggregates"][p]["switching"].values()) == core["aggregates"][p]["overall"]["pairs"] for p in c["partitions"]), "strict_no_mutation_reproducibility": before == sha(source) and remote == digest}
    gates = {k: bool(v) for k, v in gates.items()}; passed = all(gates.values())
    evidence = {"schema_version": "worldmodel-round122-evidence/1.0", "round": 122, "title": "Friction control failure audit", "passed": passed, "project_complete": False, "gates": gates, **core, "reproducibility": {"core_sha256": digest, "child_process_match": remote == digest, "upstream_unchanged": before == sha(source)}, "accepted_claim": "exact diagnostic localization of Round 121 friction failure" if passed else "no diagnostic authority", "limits": ["post-hoc analysis of frozen simulator records", "diagnostic association is not a causal controller repair", "no hardware or deployment authority"]}
    output = (CONFIG.parent / c["outputs"]["evidence"]).resolve(); output.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8"); print(json.dumps(evidence, indent=2, sort_keys=True)); return 0 if passed else 1


if __name__ == "__main__": raise SystemExit(child() if "--digest" in sys.argv else main())
