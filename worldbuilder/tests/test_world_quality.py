from service.world_quality import evaluate_world


def test_marble_gate_rejects_blurry_undercovered_world():
    audit = evaluate_world({
        "source_anchor_psnr": 27.67,
        "initial_hole_fraction": .860,
        "final_hole_fraction": .737,
    })
    assert not audit.passed
    assert any("uncovered" in reason for reason in audit.reasons)


def test_marble_gate_accepts_faithful_well_covered_world():
    audit = evaluate_world({
        "source_anchor_psnr": 32.4,
        "initial_hole_fraction": .41,
        "final_hole_fraction": .16,
    })
    assert audit.passed
    assert audit.score >= 80
