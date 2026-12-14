from __future__ import annotations

import hashlib
import io
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Optional

import numpy as np
from PIL import Image, ImageOps


@dataclass
class CVPrediction:
    detected_object: str
    category_slug: str
    confidence: float
    suggested_bin: str
    recyclable: bool
    preparation_instructions: List[str]
    disposal_precautions: str
    environmental_note: str


class BaseWasteClassifier(ABC):
    """Modular interface so a trained PyTorch / ONNX CV model can drop in seamlessly."""

    @abstractmethod
    def predict(self, image_bytes: bytes, filename_hint: Optional[str] = None) -> List[CVPrediction]:
        raise NotImplementedError


def validate_and_sanitize_image(image_bytes: bytes, max_bytes: int) -> tuple[bytes, str, int, int]:
    """Validate image magic bytes, strip EXIF metadata for privacy, and return sanitized JPEG/PNG bytes."""
    if not image_bytes or len(image_bytes) > max_bytes:
        raise ValueError(f"Image must be non-empty and under {max_bytes // (1024 * 1024)} MB.")

    try:
        with Image.open(io.BytesIO(image_bytes)) as img:
            img.verify()
        with Image.open(io.BytesIO(image_bytes)) as img:
            fmt = (img.format or "JPEG").upper()
            if fmt not in {"JPEG", "JPG", "PNG", "WEBP"}:
                raise ValueError("Unsupported image format. Please upload JPEG, PNG, or WEBP.")
            rgb = ImageOps.exif_transpose(img).convert("RGB")
            rgb.thumbnail((1280, 1280))
            out = io.BytesIO()
            rgb.save(out, format="JPEG", quality=88)
            sanitized = out.getvalue()
            sha = hashlib.sha256(sanitized).hexdigest()
            return sanitized, sha, rgb.width, rgb.height
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("Invalid or corrupted image file.") from exc


class HeuristicLocalWasteClassifier(BaseWasteClassifier):
    """
    Transparent local fallback classifier when Gemini API or a PyTorch checkpoint is not configured.
    Uses filename/context clues + color/texture statistics, intentionally keeping confidence conservative
    so the UI prompts user verification whenever confidence is low.
    """

    KEYWORD_CATALOG = [
        (["bottle", "pet", "plastic", "wrapper", "packaging", "polythene"], "Plastic packaging / water bottle", "dry_waste", "Blue Bin (Dry Waste)", True,
         ["Empty all remaining liquid.", "Rinse lightly if food-soiled and let dry.", "Crush bottle to save space and keep cap on.", "Keep separate from wet kitchen waste."],
         "Keep clean and dry; contaminated plastic cannot be recycled easily.",
         "Clean PET plastics are widely accepted by municipal MRFs and authorized recyclers in India."),
        (["paper", "newspaper", "cardboard", "box", "carton", "book"], "Paper / Cardboard packaging", "dry_waste", "Blue Bin (Dry Waste)", True,
         ["Flatten cardboard boxes.", "Keep completely dry and free of food grease.", "Bundle newspapers together for recycling or scrap dealers."],
         "Soiled or greasy paper (like oily pizza boxes) should not be mixed with clean recyclable paper.",
         "Recycling dry paper saves virgin pulp and reduces landfill methane."),
        (["can", "tin", "metal", "aluminium", "aluminum", "steel"], "Metal / Aluminium can", "dry_waste", "Blue Bin (Dry Waste)", True,
         ["Empty and rinse out residue.", "Keep sharp edges covered or intact.", "Place in dry recyclables bin."],
         "Watch out for sharp metal lids.",
         "Aluminium and steel cans can be recycled repeatedly with high material recovery."),
        (["glass", "jar", "bottle_glass"], "Glass bottle / jar", "dry_waste", "Blue Bin (Dry Waste)", True,
         ["Empty and rinse.", "Remove metal caps if possible and recycle both in dry waste.", "Wrap broken glass in thick newspaper and label clearly."],
         "Never put broken glass loose in bags; label it to protect sanitation workers.",
         "Intact glass is 100% recyclable without quality loss."),
        (["peel", "banana", "fruit", "vegetable", "food", "kitchen", "leaf", "garden", "organic", "wet"], "Organic / Kitchen & garden waste", "wet_waste", "Green Bin (Wet Waste)", False,
         ["Remove any plastic stickers, rubber bands, or foil packaging.", "Drain excess liquids.", "Place directly in the Green Wet Waste bin or home compost bin."],
         "Do not mix plastic bags or sanitary items into wet waste; use newspaper lining or bare bins.",
         "Wet organic waste can be composted or sent to municipal biomethanation plants."),
        (["battery", "cell", "paint", "chemical", "bleach", "pesticide", "bulb", "cfl", "tube", "medicine"], "Household hazardous item", "hazardous_household", "Black / Red Hazardous Waste (Special Handling)", False,
         ["Keep the item sealed in its original container or a leak-proof pouch.", "Do NOT open, puncture, crush, or dismantle the item.", "Do NOT mix with regular wet or dry bins."],
         "SAFETY WARNING: Never dismantle batteries, bulbs, or chemical containers. Hand over at authorized municipal hazardous collection points.",
         "Preventing hazardous items from entering regular waste protects soil, groundwater, and sanitation workers."),
        (["phone", "mobile", "charger", "laptop", "cable", "wire", "electronic", "ewaste", "e-waste", "circuit", "earphone"], "Electronic waste (E-Waste)", "e_waste", "Authorized E-Waste Drop-off / Collection", True,
         ["Back up and wipe personal data from devices before disposal.", "Keep batteries intact inside devices; do not break screens or casings.", "Schedule an authorized e-waste pickup or drop at an authorized collection centre."],
         "SAFETY WARNING: Do not burn or dismantle electronics; circuit boards and batteries contain heavy metals.",
         "Authorized e-waste recyclers recover copper, gold, and rare metals safely under India's E-Waste Management Rules, 2022."),
        (["pad", "diaper", "sanitary", "bandage", "mask", "cotton"], "Sanitary / Biomedical household waste", "sanitary_waste", "Red / Marked Sanitary Bin (Wrapped Separately)", False,
         ["Wrap securely in newspaper or biodegradable paper pouch.", "Mark clearly (e.g., red dot) as per Solid Waste Management Rules, 2016.", "Never flush down toilets or mix into wet/dry recyclables."],
         "Hygienic wrapping protects municipal waste handlers from infection risks.",
         "Municipalities route wrapped sanitary waste for safe incineration or designated disposal."),
        (["brick", "concrete", "debris", "rubble", "tile", "construction", "cement"], "Construction & Demolition (C&D) waste", "special_waste", "Designated C&D Collection Service", True,
         ["Keep C&D debris separate from household wet and dry waste.", "Store in sturdy sacks and schedule bulk C&D municipal pickup.", "Do not dump on roadsides, drains, or open plots."],
         "Dust and heavy rubble require protective handling and authorized transport.",
         "C&D debris can be crushed into recycled aggregates at municipal C&D processing plants."),
        (["cloth", "textile", "shirt", "jeans", "fabric", "shoe"], "Textile / Clothing item", "special_waste", "Textile Reuse / Dry Drop-off", True,
         ["If clean and wearable, donate to local NGOs or reuse centres.", "If torn/unusable, keep dry and clean for textile recycling drives."],
         "Keep dry to prevent mildew.",
         "Donating or recycling textiles extends garment lifecycle and reduces landfill volume."),
    ]

    def predict(self, image_bytes: bytes, filename_hint: Optional[str] = None) -> List[CVPrediction]:
        hint = (filename_hint or "").lower()
        for keywords, obj_name, slug, bin_name, recyclable, prep, prec, env_note in self.KEYWORD_CATALOG:
            if any(k in hint for k in keywords):
                return [
                    CVPrediction(
                        detected_object=obj_name,
                        category_slug=slug,
                        confidence=0.62,  # Conservative local confidence -> encourages user confirmation
                        suggested_bin=bin_name,
                        recyclable=recyclable,
                        preparation_instructions=prep,
                        disposal_precautions=prec,
                        environmental_note=env_note,
                    )
                ]

        # Basic color/brightness image inspection when filename offers no hint
        with Image.open(io.BytesIO(image_bytes)) as img:
            arr = np.asarray(img.resize((64, 64)).convert("RGB"), dtype=np.float32)
        mean_rgb = arr.mean(axis=(0, 1))
        r, g, b = float(mean_rgb[0]), float(mean_rgb[1]), float(mean_rgb[2])

        if g > r * 1.12 and g > b * 1.12:
            return [
                CVPrediction(
                    detected_object="Possible organic / garden or green packaging item (unverified)",
                    category_slug="wet_waste",
                    confidence=0.41,
                    suggested_bin="Green Bin (Wet Waste) — please verify",
                    recyclable=False,
                    preparation_instructions=[
                        "Check if the item is organic food/garden matter or green plastic packaging.",
                        "If organic, remove stickers/wrappers and place in Wet Waste.",
                        "If plastic/paper, correct the category to Dry Waste below.",
                    ],
                    disposal_precautions="Local heuristic confidence is low without AI vision API key. Please confirm or correct the category.",
                    environmental_note="Properly separating wet and dry waste prevents contamination of recyclables.",
                )
            ]

        return [
            CVPrediction(
                detected_object="Unidentified household item (requires user verification)",
                category_slug="dry_waste",
                confidence=0.38,
                suggested_bin="Blue Bin (Dry Waste) — please confirm category",
                recyclable=True,
                preparation_instructions=[
                    "Check whether the item is dry packaging, organic food waste, e-waste, or hazardous.",
                    "If it contains chemicals, batteries, or sharp parts, switch category to Hazardous or E-Waste.",
                    "Rinse and dry clean recyclable items before placing in the Dry Waste bin.",
                ],
                disposal_precautions="Low confidence classification: do not rely solely on automated detection for hazardous or unfamiliar materials.",
                environmental_note="Configuring GEMINI_API_KEY on the backend enables multi-object Gemini Vision analysis.",
            )
        ]
