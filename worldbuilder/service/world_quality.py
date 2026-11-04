"""Quality contract for panorama-derived navigable Gaussian worlds."""
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class WorldQuality:
    passed: bool
    score: float
    source_psnr: float
    initial_holes: float
    final_holes: float
    hole_reduction: float
    reasons: tuple[str, ...]

    def json(self):
        value = asdict(self)
        value["reasons"] = list(self.reasons)
        return value


def evaluate_world(metrics: dict, *, profile: str = "marble") -> WorldQuality:
    """Reject worlds that cannot sustain movement without obvious holes or blur."""
    source_psnr = float(metrics.get("source_anchor_psnr", 0.0))
    initial = max(0.0, min(1.0, float(metrics.get("initial_hole_fraction", 1.0))))
    final = max(0.0, min(1.0, float(metrics.get("final_hole_fraction", 1.0))))
    reduction = max(0.0, initial - final)
    limits = {
        "balanced": (27.0, 0.42, 0.08),
        "maximum": (29.0, 0.30, 0.12),
        "marble": (30.0, 0.24, 0.15),
    }
    min_psnr, max_holes, min_reduction = limits.get(profile, limits["marble"])
    reasons = []
    if source_psnr < min_psnr:
        reasons.append(f"source fidelity {source_psnr:.1f} dB is below {min_psnr:.1f} dB")
    if final > max_holes:
        reasons.append(f"uncovered novel views are {final:.1%}; maximum is {max_holes:.1%}")
    if initial > max_holes and reduction < min_reduction:
        reasons.append(f"coverage improved by only {reduction:.1%}; minimum is {min_reduction:.1%}")
    fidelity = min(1.0, source_psnr / 34.0)
    coverage = 1.0 - final
    improvement = min(1.0, reduction / 0.35)
    score = round(100.0 * (0.4 * fidelity + 0.45 * coverage + 0.15 * improvement), 1)
    return WorldQuality(not reasons, score, source_psnr, initial, final, reduction, tuple(reasons))
