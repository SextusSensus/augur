import queue
import threading

from fastapi.testclient import TestClient

from service import hy_pano_app as controller


def test_health_exposes_custom_panorama_engine():
    response = TestClient(controller.app).get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["engine"] == "Aetheria Panorama Engine"
    assert body["precision"] == "optimized"
    assert body["worker_template"] == "qwen-360-worker-v1"
    assert body["world_worker_template"] == "worldgen-a100-v1"
    paths = controller.app.openapi()["paths"]
    assert "/api/worlds/generate" in paths


def test_scene_director_adds_material_and_spherical_knowledge():
    response = TestClient(controller.app).post("/api/direct-prompt", json={"prompt": "A modern room with a leather chair, glass wall and stone floor at night"})
    assert response.status_code == 200
    body = response.json()
    assert body["scene_type"] == "interior"
    assert body["lighting"] == "night"
    assert set(body["materials"]) == {"stone", "glass", "leather"}
    assert "exact 2:1 spherical image" in body["prompt"]


def test_object_studio_is_isolated_and_wired():
    client = TestClient(controller.app)
    assert client.get("/model").status_code == 200
    paths = controller.app.openapi()["paths"]
    assert "/api/models/text" in paths
    assert "/api/models/image" in paths
    assert "/api/models/scan" in paths
    assert "/api/models/delivery/{job_id}/{filename}" in paths
    assert controller.MODEL_WORKER_TEMPLATE == "aetheria-object-l4-v1"
    assert controller.MODEL_TEXT_WORKER_TEMPLATE == "aetheria-object-a100-v1"


def test_generate_rejects_missing_cloud_configuration(monkeypatch):
    monkeypatch.setattr(controller, "PROJECT_ID", "")
    monkeypatch.setattr(controller, "GCS_BUCKET", "")
    response = TestClient(controller.app).post("/api/generate", json={"prompt": "A detailed room"})
    assert response.status_code == 503
    assert "run-local.ps1" in response.json()["detail"]


def test_panorama_worker_contract_reaches_complete_and_cleans_up(monkeypatch):
    events = queue.Queue()
    cancel = threading.Event()
    deleted = []
    statuses = iter([
        None,
        {"type": "progress", "progress": 42, "message": "Reasoning"},
        {"type": "complete", "progress": 100, "message": "Ready", "image_url": "/outputs/pano.png"},
    ])
    monkeypatch.setattr(controller, "POLL_SECONDS", 0.001)
    monkeypatch.setattr(controller, "upload_request", lambda *_args: None)
    monkeypatch.setattr(controller, "create_worker", lambda *_args: None)
    monkeypatch.setattr(controller, "read_status", lambda _job_id: next(statuses))
    monkeypatch.setattr(controller, "delete_worker", lambda *args: deleted.append(args))

    payload = controller.GenerateRequest(prompt="A coherent modern room")
    controller.worker_thread(payload, events, cancel, "e2ejob")
    emitted = []
    while True:
        item = events.get_nowait()
        if item is None:
            break
        emitted.append(item)

    assert emitted[-1]["type"] == "complete"
    assert emitted[-1]["image_url"] == "/outputs/pano.png"
    assert deleted == [("e2ejob",)]


def test_world_worker_stops_on_quality_rejection(monkeypatch):
    events = queue.Queue()
    cancel = threading.Event()
    deleted = []
    statuses = iter([{"type": "quality_rejected", "progress": 100, "message": "Too many holes"}])
    monkeypatch.setattr(controller, "POLL_SECONDS", 0.001)
    monkeypatch.setattr(controller, "job_blob", lambda *_args: type("Blob", (), {"upload_from_string": lambda *_a, **_k: None})())
    monkeypatch.setattr(controller, "create_world_worker", lambda *_args: None)
    monkeypatch.setattr(controller, "read_status", lambda _job_id: next(statuses))
    monkeypatch.setattr(controller, "delete_world_worker", lambda *args: deleted.append(args))
    payload = controller.WorldBuildRequest(panorama_url="/outputs/pano.png")
    controller.world_worker_thread(payload, events, cancel, "worldjob")
    emitted = []
    while True:
        item = events.get_nowait()
        if item is None: break
        emitted.append(item)
    assert emitted[-1]["type"] == "quality_rejected"
    assert deleted == [("worldjob",)]
