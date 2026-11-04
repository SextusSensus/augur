"""Deterministic scene-aware prompt direction for Qwen 360."""

from dataclasses import dataclass, asdict


SCENES = {
    "interior": ("room", "interior", "hall", "kitchen", "bedroom", "office", "lobby", "castle"),
    "urban": ("city", "street", "alley", "plaza", "cyberpunk", "station"),
    "nature": ("forest", "mountain", "beach", "desert", "valley", "jungle", "garden"),
}

MATERIALS = {
    "wood": "visible grain direction, joinery, pores, edge wear, physically plausible roughness",
    "stone": "mineral variation, fine pores, cut edges, mortar joints, subtle weathering",
    "metal": "correct metallic reflections, brushed or cast microtexture, crisp manufactured edges",
    "glass": "controlled highlights, realistic transmission and reflections, clearly visible exterior beyond",
    "fabric": "readable weave, stitched seams, piping, natural folds and contact shadows",
    "leather": "fine grain, stitching, gentle creasing, realistic semi-matte response",
    "water": "Fresnel reflections, depth variation, small coherent ripples, transparent shallows",
}

MATERIAL_ALIASES = {
    "wood": ("wood", "oak", "walnut", "timber", "mahogany"),
    "stone": ("stone", "marble", "travertine", "limestone", "granite", "slate"),
    "metal": ("metal", "brass", "bronze", "steel", "iron", "aluminum", "chrome"),
    "glass": ("glass", "glazed", "window"),
    "fabric": ("fabric", "boucle", "bouclé", "velvet", "linen", "wool", "upholstery"),
    "leather": ("leather", "suede"),
    "water": ("water", "pool", "lake", "ocean", "river"),
}


@dataclass(frozen=True)
class PromptPlan:
    prompt: str
    scene_type: str
    lighting: str
    materials: tuple[str, ...]

    def json(self):
        return asdict(self)


def _detect(text: str, choices: dict[str, tuple[str, ...]], fallback: str) -> str:
    lowered = text.lower()
    return next((kind for kind, words in choices.items() if any(word in lowered for word in words)), fallback)


def direct_prompt(user_prompt: str) -> PromptPlan:
    text = " ".join(user_prompt.strip().split())
    scene = _detect(text, SCENES, "environment")
    lowered = text.lower()
    if any(x in lowered for x in ("night", "moonlit", "blue hour", "neon")):
        lighting = "night"
    elif any(x in lowered for x in ("sunset", "golden hour", "sunrise")):
        lighting = "golden"
    elif scene == "interior":
        lighting = "interior"
    else:
        lighting = "daylight"

    found = tuple(name for name, aliases in MATERIAL_ALIASES.items() if any(alias in lowered for alias in aliases))
    material_text = "; ".join(MATERIALS[name] for name in found) or (
        "physically based materials with readable microtexture, correct roughness, contact shadows, "
        "clean edges, and scale-appropriate construction detail"
    )
    scene_rules = {
        "interior": "one coherent floor plan, continuous walls floor and ceiling, believable structural supports, usable circulation, correctly scaled furniture",
        "urban": "one connected street network, consistent building facades, readable storefront and road construction, believable distance scale",
        "nature": "continuous terrain, botanically and geologically plausible forms, layered foreground midground and distant landscape",
        "environment": "one continuous place with consistent scale, connected surfaces, plausible construction and clear spatial hierarchy",
    }[scene]
    light_rules = {
        "night": "controlled practical lights, preserved shadow detail, crisp highlights without bloom, readable dark materials",
        "golden": "warm directional sunlight, realistic soft bounce light, preserved highlight detail, dimensional contact shadows",
        "interior": "motivated practical lighting plus soft window fill, realistic global illumination, balanced exposure inside and outside",
        "daylight": "natural directional daylight, realistic atmospheric depth, balanced dynamic range and grounded shadows",
    }[lighting]
    directed = (
        f"{text}. Photorealistic architectural/environment photography. {scene_rules}. "
        f"Material specification: {material_text}. Lighting specification: {light_rules}. "
        "Every described object has recognizable real-world construction, crisp silhouette, fine surface detail, correct attachment, scale and contact shadow. "
        "Sharp foreground and midground, readable background, high micro-contrast without halos, natural color separation, cinematic composition. "
        "Empty scene unless people were explicitly requested. Ultra HD, 4K, photographic realism. "
        "Equirectangular 360 degree panorama with equirectangular projection, one fixed eye-level viewpoint, exact 2:1 spherical image, level horizon, continuous architecture, left and right borders connect seamlessly."
    )
    return PromptPlan(directed, scene, lighting, found)
