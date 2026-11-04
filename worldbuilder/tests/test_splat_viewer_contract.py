from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_3dgs_viewer_exposes_navigation_and_loading_contract():
    html = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
    script = (ROOT / "static" / "splat-viewer.js").read_text(encoding="utf-8")
    for control in ("splat-fullscreen", "splat-save-camera", "splat-reset-camera", "splat-fov", "splat-progress"):
        assert control in html
    assert "progressiveLoad: true" in script
    assert "KeyW" in script and "KeyA" in script and "KeyS" in script and "KeyD" in script
    assert "localStorage.setItem('aetheria:splat-start'" in script
    assert "requestFullscreen" in script
    assert "try { await shell.requestPointerLock(); }" in script
    assert "aetheria:splat-ready" in script
    assert "mode-walk" in html and "enter-world" in html
    assert "setFarField" in script and "SphereGeometry" in script


def test_panorama_and_splat_viewers_share_one_threejs_instance():
    app = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
    splat = (ROOT / "static" / "splat-viewer.js").read_text(encoding="utf-8")
    assert "https://esm.sh/three@0.185.1/es2022/three.mjs" in app
    assert "gaussian-splats-3d@0.4.7?bundle" in splat
