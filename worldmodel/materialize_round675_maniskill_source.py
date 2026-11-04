from __future__ import annotations

import hashlib
import json
import shutil
import urllib.request
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SPEC_PATH = ROOT / "specs" / "round675_fresh_source_selection.json"
FREEZE_AUDIT = ROOT / "build-round675-source" / "round675-fresh-source-freeze-audit.json"
DOWNLOAD_DIR = ROOT / "build-round675-source" / "downloaded-trajectories"
EXTRACT_DIR = ROOT / "data" / "round675-maniskill"
MANIFEST_PATH = ROOT / "build-round675-source" / "round675-source-materialization.json"
EXPECTED_FREEZE_EVIDENCE_ID = "ed3398d89d46fc0ab95d3392762c8b6b382599ef8b4a857b474f42528c21246b"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def safe_members(archive: zipfile.ZipFile, destination: Path) -> list[zipfile.ZipInfo]:
    base = destination.resolve()
    members = archive.infolist()
    for member in members:
        target = (destination / member.filename).resolve()
        if target != base and base not in target.parents:
            raise ValueError(f"unsafe archive member: {member.filename}")
    return members


def main() -> None:
    spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    freeze = json.loads(FREEZE_AUDIT.read_text(encoding="utf-8"))
    if not freeze.get("passed") or freeze.get("evidence_id") != EXPECTED_FREEZE_EVIDENCE_ID:
        raise ValueError("pre-value freeze evidence mismatch")
    if MANIFEST_PATH.exists() or DOWNLOAD_DIR.exists() or EXTRACT_DIR.exists():
        raise FileExistsError("Round 675 materialization is one-shot; output already exists")

    DOWNLOAD_DIR.mkdir(parents=True)
    EXTRACT_DIR.mkdir(parents=True)
    records = []
    try:
        for task in spec["tasks"]:
            env_id = task["env_id"]
            url = spec["immutable_download_url_template"].replace("{ENV_ID}", env_id)
            archive_path = DOWNLOAD_DIR / f"{env_id}.zip"
            with urllib.request.urlopen(url) as response, archive_path.open("xb") as output:
                shutil.copyfileobj(response, output)
            archive_sha256 = sha256_file(archive_path)
            task_extract = EXTRACT_DIR / env_id
            task_extract.mkdir()
            with zipfile.ZipFile(archive_path, "r") as archive:
                members = safe_members(archive, task_extract)
                archive.extractall(task_extract)
            records.append(
                {
                    "env_id": env_id,
                    "url": url,
                    "archive_bytes": archive_path.stat().st_size,
                    "archive_sha256": archive_sha256,
                    "member_count": len(members),
                    "member_names_sha256": hashlib.sha256(
                        "\n".join(sorted(x.filename for x in members)).encode("utf-8")
                    ).hexdigest(),
                }
            )
    except Exception:
        # Preserve partial materialization for forensic inspection; never retry in place.
        raise

    manifest = {
        "schema_version": 1,
        "round": 675,
        "source_release": spec["source"]["release"],
        "source_git_commit": spec["source"]["git_commit"],
        "dataset_commit": spec["source"]["dataset_commit"],
        "freeze_evidence_id": EXPECTED_FREEZE_EVIDENCE_ID,
        "records": records,
        "values_opened": True,
        "training_started": False,
        "calibration_or_test_values_opened": False,
        "claim_boundary": "Archives were materialized; role assignment, tensorization, training, calibration, and evaluation are not authorized by this manifest."
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
