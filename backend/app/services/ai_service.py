from __future__ import annotations

import base64
import json
from typing import Any, Dict, List, Optional

import httpx
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.models.recycling import RecyclingFacility
from app.services.cv_pipeline import CVPrediction, HeuristicLocalWasteClassifier
from app.services.rag_service import retrieve_relevant_chunks


WASTEWISE_SYSTEM_PROMPT = """You are WasteWise AI, a knowledgeable and responsible waste management assistant.
Help users identify, segregate, recycle and dispose of waste responsibly.
Explain waste management in simple language.
Prioritize local municipal waste segregation rules when verified.
Never invent recycling facilities, municipal collection schedules or waste disposal regulations.
If local rules are unavailable, explain that the user should confirm with their municipal authority.
Never recommend unsafe handling of hazardous materials.
Clearly distinguish recyclable, compostable and non-recyclable materials."""

LANGUAGE_NAMES = {
    "en": "English",
    "kn": "Kannada",
    "hi": "Hindi",
    "ta": "Tamil",
    "te": "Telugu",
    "ml": "Malayalam",
    "mr": "Marathi",
    "bn": "Bengali",
    "gu": "Gujarati",
    "pa": "Punjabi",
}


class WasteWiseAIService:
    def __init__(self) -> None:
        self.local_cv = HeuristicLocalWasteClassifier()

    async def analyze_waste_image(
        self,
        image_bytes: bytes,
        filename_hint: Optional[str],
        city: Optional[str],
        language: str,
    ) -> Dict[str, Any]:
        settings = get_settings()
        if settings.gemini_configured:
            try:
                gemini_result = await self._call_gemini_vision(image_bytes, city, language)
                if gemini_result:
                    return gemini_result
            except Exception:
                # Fall back gracefully without masking uncertainty
                pass

        predictions: List[CVPrediction] = self.local_cv.predict(image_bytes, filename_hint=filename_hint)
        low_conf = any(p.confidence < 0.70 for p in predictions)
        return {
            "inference_mode": "local_heuristic" if not settings.gemini_configured else "local_fallback",
            "low_confidence_warning": low_conf,
            "overall_summary": (
                "Analyzed using the local fallback classifier (Gemini Vision API key not configured on server). "
                "Please verify the detected category below before disposal."
            ),
            "items": [
                {
                    "detected_object": p.detected_object,
                    "category_slug": p.category_slug,
                    "confidence": p.confidence,
                    "suggested_bin": p.suggested_bin,
                    "recyclable": p.recyclable,
                    "preparation_instructions": p.preparation_instructions,
                    "disposal_precautions": p.disposal_precautions,
                    "environmental_note": p.environmental_note,
                }
                for p in predictions
            ],
        }

    async def _call_gemini_vision(
        self,
        image_bytes: bytes,
        city: Optional[str],
        language: str,
    ) -> Optional[Dict[str, Any]]:
        settings = get_settings()
        lang_label = LANGUAGE_NAMES.get(language, "English")
        b64_img = base64.b64encode(image_bytes).decode("ascii")
        prompt = (
            f"Analyze this waste image for a user in India (city context: {city or 'unspecified'}). "
            f"Respond in {lang_label}. Return ONLY valid JSON with keys: "
            '{"overall_summary": str, "items": [{"detected_object": str, '
            '"category_slug": "wet_waste|dry_waste|hazardous_household|e_waste|sanitary_waste|special_waste", '
            '"confidence": float (0..1), "suggested_bin": str, "recyclable": bool, '
            '"preparation_instructions": [str], "disposal_precautions": str, "environmental_note": str}]}. '
            "Rules: Support multiple objects if visible. Never claim certainty if unclear (lower confidence < 0.65). "
            "Never identify unknown chemicals solely from appearance. Never advise opening, dismantling, or touching hazardous items directly. "
            "Remind user to confirm municipal rules locally."
        )
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{settings.GEMINI_MODEL}:generateContent?key={settings.GEMINI_API_KEY}"
        )
        payload = {
            "systemInstruction": {"parts": [{"text": WASTEWISE_SYSTEM_PROMPT}]},
            "contents": [
                {
                    "parts": [
                        {"text": prompt},
                        {"inlineData": {"mimeType": "image/jpeg", "data": b64_img}},
                    ]
                }
            ],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2},
        }
        async with httpx.AsyncClient(timeout=25.0) as client:
            resp = await client.post(url, json=payload)
            resp.raise_for_status()
            data = resp.json()

        raw_text = (
            data.get("candidates", [{}])[0]
            .get("content", {})
            .get("parts", [{}])[0]
            .get("text", "")
        )
        parsed = json.loads(raw_text)
        items = parsed.get("items", [])
        if not items:
            return None
        low_conf = any(float(item.get("confidence", 0.5)) < 0.70 for item in items)
        return {
            "inference_mode": "gemini_vision",
            "low_confidence_warning": low_conf,
            "overall_summary": parsed.get("overall_summary", "Image analyzed by Gemini Vision."),
            "items": items,
        }

    async def chat(
        self,
        db: Session,
        message: str,
        language: str = "en",
        city: Optional[str] = None,
        history: Optional[List[Dict[str, str]]] = None,
    ) -> Dict[str, Any]:
        settings = get_settings()
        retrieved = retrieve_relevant_chunks(db, message, city=city, top_k=3)
        sources = [
            {
                "document_title": doc.title,
                "publisher": doc.publisher,
                "applicable_region": doc.applicable_region,
                "verification_status": doc.verification_status,
                "source_url": doc.source_url,
                "relevance_score": score,
            }
            for _chunk, doc, score in retrieved
        ]

        facility_hint = self._find_relevant_facilities(db, message, city)

        if settings.gemini_configured:
            try:
                gemini_reply = await self._call_gemini_chat(
                    message=message,
                    language=language,
                    city=city,
                    retrieved_context="\n\n".join(
                        f"[{doc.title} - {doc.publisher}]: {chunk.content}" for chunk, doc, _ in retrieved
                    ),
                    facility_hint=facility_hint,
                    history=history or [],
                )
                if gemini_reply:
                    return {
                        "reply": gemini_reply,
                        "inference_mode": "gemini_rag",
                        "sources": sources,
                        "recommended_facilities": facility_hint,
                        "follow_up_questions": self._default_follow_ups(message, language),
                    }
            except Exception:
                pass

        # Grounded local RAG response when Gemini API key is not configured
        reply = self._build_local_rag_response(message, language, city, retrieved, facility_hint)
        return {
            "reply": reply,
            "inference_mode": "rag_local",
            "sources": sources,
            "recommended_facilities": facility_hint,
            "follow_up_questions": self._default_follow_ups(message, language),
        }

    async def _call_gemini_chat(
        self,
        message: str,
        language: str,
        city: Optional[str],
        retrieved_context: str,
        facility_hint: List[Dict[str, Any]],
        history: List[Dict[str, str]],
    ) -> Optional[str]:
        settings = get_settings()
        lang_label = LANGUAGE_NAMES.get(language, "English")
        context_block = (
            f"User language: {lang_label}. User city: {city or 'Not specified'}.\n"
            f"Verified Knowledge Context:\n{retrieved_context or 'No specific document matched.'}\n\n"
            f"Database Facilities (only cite these if relevant, never invent others):\n"
            f"{json.dumps(facility_hint, ensure_ascii=False)}"
        )
        contents = []
        for turn in history[-6:]:
            role = "user" if turn.get("role") == "user" else "model"
            contents.append({"role": role, "parts": [{"text": turn.get("content", "")}]})
        contents.append(
            {
                "role": "user",
                "parts": [{"text": f"{context_block}\n\nUser question: {message}"}],
            }
        )
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{settings.GEMINI_MODEL}:generateContent?key={settings.GEMINI_API_KEY}"
        )
        payload = {
            "systemInstruction": {"parts": [{"text": WASTEWISE_SYSTEM_PROMPT}]},
            "contents": contents,
            "generationConfig": {"temperature": 0.3},
        }
        async with httpx.AsyncClient(timeout=25.0) as client:
            resp = await client.post(url, json=payload)
            resp.raise_for_status()
            data = resp.json()
        return (
            data.get("candidates", [{}])[0]
            .get("content", {})
            .get("parts", [{}])[0]
            .get("text")
        )

    def _find_relevant_facilities(
        self, db: Session, message: str, city: Optional[str]
    ) -> List[Dict[str, Any]]:
        q = db.query(RecyclingFacility).filter(RecyclingFacility.is_deleted.is_(False))
        if city:
            city_matches = q.filter(RecyclingFacility.city.ilike(f"%{city}%")).limit(3).all()
        else:
            city_matches = []
        if not city_matches:
            low = message.lower()
            if any(k in low for k in ["phone", "phones", "laptop", "e-waste", "ewaste", "charger", "battery", "batteries"]):
                city_matches = q.filter(RecyclingFacility.facility_type == "e_waste_point").limit(3).all()
            elif any(k in low for k in ["compost", "kitchen", "wet"]):
                city_matches = q.filter(RecyclingFacility.facility_type == "composting_facility").limit(3).all()
        return [
            {
                "id": f.id,
                "name": f.name,
                "facility_type": f.facility_type,
                "city": f.city,
                "address": f.address,
                "verification_status": f.verification_status,
                "source": f.source,
            }
            for f in city_matches
        ]

    def _build_local_rag_response(
        self,
        message: str,
        language: str,
        city: Optional[str],
        retrieved: List[Any],
        facilities: List[Dict[str, Any]],
    ) -> str:
        low = message.lower()
        lines: List[str] = []
        if any(k in low for k in ["battery", "batteries", "chemical", "chemicals", "paint", "paints", "bleach", "bulb", "bulbs", "hazardous"]):
            lines.append(
                "**Hazardous Household Waste Guidance:** Keep batteries, paint tins, and chemicals sealed in their original containers. "
                "Do NOT open, puncture, crush, or mix them with wet or dry bins. Store safely and hand them over at an authorized municipal hazardous waste collection point."
            )
        elif any(k in low for k in ["phone", "phones", "mobile", "charger", "chargers", "laptop", "laptops", "e-waste", "ewaste", "computer", "computers"]):
            lines.append(
                "**E-Waste Guidance (Recyclable via Authorized Channels):** Back up and wipe your personal data. Keep the battery inside the device without dismantling it. "
                "Drop it at a CPCB/SPCB-authorized e-waste collection point or schedule an authorized e-waste pickup."
            )
        elif any(k in low for k in ["bottle", "bottles", "plastic", "newspaper", "newspapers", "paper", "cardboard", "can", "cans", "glass"]):
            lines.append(
                "**Dry Waste Guidance (Recyclable):** Empty liquids, lightly rinse if soiled, and keep clean and dry before placing in the **Blue Dry Waste bin**. "
                "Clean paper, cardboard, PET bottles, and metal cans can also be sold or handed to verified recyclers or scrap dealers."
            )
        elif any(k in low for k in ["kitchen", "compost", "wet", "peel", "food", "vegetable", "fruit"]):
            lines.append(
                "**Wet Waste & Composting Guidance (Compostable):** Separate fruit/vegetable peels, cooked leftovers, and garden trimmings into the **Green Wet Waste bin**. "
                "Remove plastic stickers or bags. For home composting, layer green kitchen waste with dry brown leaves/cocopeat in an aerated bin and keep it moist (not soggy)."
            )
        elif any(k in low for k in ["construction", "debris", "rubble", "cement", "brick"]):
            lines.append(
                "**Construction & Demolition (C&D) Waste:** Never mix debris with household bins or dump on roadsides. "
                "Bag rubble separately and book a dedicated municipal C&D pickup or take it to an authorized C&D processing site."
            )
        elif any(k in low for k in ["apartment", "society", "reduce"]):
            lines.append(
                "**Apartment Waste Reduction Steps:** Enforce 3-way source segregation (Wet, Dry, Domestic Hazardous/Sanitary), set up on-site aerobic composting for wet waste, "
                "create a dry-waste sorting room for clean recyclables, and host quarterly e-waste collection drives."
            )
        else:
            lines.append(
                "**General Waste Segregation Guidance (India SWM Rules, 2016):** Separate waste at source into **Wet (Green)** for compostable organics, "
                "**Dry (Blue)** for clean recyclables like paper/plastic/metal/glass, and **Domestic Hazardous/Sanitary (Black/Red wrapped)**."
            )

        if retrieved:
            lines.append("\n**Relevant Grounded Reference:**")
            for chunk, doc, _score in retrieved[:2]:
                lines.append(f"- *{doc.title}* ({doc.publisher}): {chunk.content[:240]}...")

        if facilities:
            lines.append("\n**Recorded Facilities in WasteWise Database:**")
            for fac in facilities:
                lines.append(
                    f"- {fac['name']} ({fac['city']}) — Status: `{fac['verification_status']}` ({fac['source']})"
                )

        city_note = (
            f"Please confirm exact collection timings and ward-level rules with the municipal authority in {city}."
            if city
            else "Local municipal collection schedules vary by ward; please confirm exact timings with your local municipal body."
        )
        lines.append(f"\n*Note:* {city_note}")
        if language != "en":
            lines.append(
                f"*(Configured language: {LANGUAGE_NAMES.get(language, language)}. Set `GEMINI_API_KEY` on the backend for full natural-language translation in {LANGUAGE_NAMES.get(language, language)}.)*"
            )
        return "\n".join(lines)

    def _default_follow_ups(self, message: str, language: str) -> List[str]:
        return [
            "Which bin should soiled food packaging go into?",
            "How do I find an authorized e-waste drop-off point nearby?",
            "How can my apartment start home composting?",
        ]


ai_service = WasteWiseAIService()
