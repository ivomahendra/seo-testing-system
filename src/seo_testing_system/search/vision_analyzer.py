"""Local Qwen3-VL SERP interpretation with conservative deterministic validation."""

import base64
import json
import re
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

from seo_testing_system.models import ObservationStatus
from seo_testing_system.search.url_matcher import urls_match

SYSTEM_PROMPT = """You analyze a screenshot of a Google Search results page.
Use only visible pixels. Never infer hidden results or invent URLs, titles, or ranks.
Return JSON only with this schema:
{
 "page_type": "SERP" | "CAPTCHA" | "OTHER",
 "results": [
   {"title": "visible title", "visible_url": "visible URL or breadcrumb, empty if unreadable",
    "is_organic": true | false | null, "confidence": 0.0}
 ],
 "complete": true | false,
 "notes": "short explanation"
}
List visible result blocks in top-to-bottom order, including ads and non-organic blocks
with is_organic=false. Use null if classification is uncertain. Do not count navigation,
knowledge panels, AI overview, maps, or other modules as organic listings. Confidence
must reflect visual certainty, not whether a result is relevant. If a CAPTCHA, unusual
traffic warning, or access-denied screen is visible, page_type must be CAPTCHA.
Do not estimate results below the screenshot or claim a full page was inspected."""


def normalize_text(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", value.casefold())


def _parse_model_json(content: str) -> dict:
    cleaned = content.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^\`\`\`(?:json)?\s*|\s*\`\`\`$", "", cleaned)
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("Respons VLM tidak berisi objek JSON.")
    value = json.loads(cleaned[start : end + 1])
    if not isinstance(value, dict):
        raise ValueError("Respons VLM bukan objek JSON.")
    return value


def analyze_screenshot(
    image_path: str | Path,
    ocr_text: str,
    *,
    model: str = "qwen3-vl:4b",
    ollama_url: str = "http://127.0.0.1:11434",
    timeout_seconds: int = 240,
) -> dict:
    """Ask the local Ollama VLM to classify visible SERP blocks."""
    image = base64.b64encode(Path(image_path).read_bytes()).decode("ascii")
    payload = {
        "model": model,
        "stream": False,
        "format": "json",
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": "Analyze this screenshot. OCR text from the same image follows:\n"
                + ocr_text[:16000],
                "images": [image],
            },
        ],
        "options": {"temperature": 0},
    }
    request = urllib.request.Request(
        ollama_url.rstrip("/") + "/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout_seconds) as response:
            body = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Tidak dapat menganalisis screenshot melalui Ollama lokal: {exc}") from exc
    content = body.get("message", {}).get("content", "")
    return _parse_model_json(content)


def _ocr_supports_result(result: dict, ocr_text: str) -> bool:
    title = normalize_text(str(result.get("title", "")))
    visible = normalize_text(str(result.get("visible_url", "")))
    recognized = normalize_text(ocr_text)
    title_ok = len(title) >= 8 and title in recognized
    if not visible:
        return title_ok
    # URL text is often rendered as breadcrumb punctuation; verify each meaningful
    # host/path token rather than requiring identical punctuation.
    parsed = urlsplit(str(result.get("visible_url", "")))
    host = normalize_text(parsed.hostname or "")
    path_tokens = [normalize_text(part) for part in parsed.path.split("/") if len(part) > 2]
    url_ok = bool(host) and host in recognized and all(token in recognized for token in path_tokens)
    return title_ok and url_ok


def evaluate_serp_analysis(
    analysis: dict,
    ocr_text: str,
    target_url: str,
    *,
    minimum_confidence: float = 0.75,
) -> dict:
    """Convert model suggestions into an observation without trusting model ranks."""
    page_type = analysis.get("page_type")
    if page_type == "CAPTCHA":
        return {
            "status": ObservationStatus.BLOCKED,
            "organic_count": 0,
            "position": None,
            "matched_url": None,
            "confidence": 1.0,
            "notes": "CAPTCHA/access-denied terdeteksi; observasi dihentikan.",
        }
    if page_type != "SERP" or not isinstance(analysis.get("results"), list):
        return {
            "status": ObservationStatus.INCONCLUSIVE,
            "organic_count": 0,
            "position": None,
            "matched_url": None,
            "confidence": 0.0,
            "notes": "VLM tidak dapat memastikan bahwa screenshot merupakan SERP.",
        }

    organic_count = 0
    uncertain_before_target = False
    target_position = None
    matched_url = None
    confidence_values = []
    uncertain = False

    for item in analysis["results"]:
        if not isinstance(item, dict):
            uncertain = True
            continue
        try:
            confidence = float(item.get("confidence", 0))
        except (TypeError, ValueError):
            confidence = 0.0
        confidence = min(1.0, max(0.0, confidence))
        confidence_values.append(confidence)
        organic = item.get("is_organic")
        evidence_ok = _ocr_supports_result(item, ocr_text)
        if organic not in (True, False) or confidence < minimum_confidence or not evidence_ok:
            uncertain = True
            if target_position is None:
                uncertain_before_target = True
            continue
        if organic:
            organic_count += 1
            visible_url = str(item.get("visible_url", "")).strip()
            try:
                exact_match = bool(visible_url) and urls_match(
                    target_url, visible_url if "://" in visible_url else "https://" + visible_url
                )
            except ValueError:
                exact_match = False
            if exact_match and target_position is None:
                target_position = organic_count
                matched_url = visible_url

    model_confidence = (
        sum(confidence_values) / len(confidence_values) if confidence_values else 0.0
    )
    if target_position is not None and not uncertain_before_target:
        status = ObservationStatus.FOUND
        notes = "Target URL cocok dengan URL yang terbaca pada screenshot."
    elif target_position is not None or uncertain:
        status = ObservationStatus.INCONCLUSIVE
        notes = "Ada hasil atau klasifikasi visual yang tidak dapat diverifikasi dengan OCR."
        target_position = None
        matched_url = None
    else:
        status = ObservationStatus.NOT_FOUND_IN_SCOPE
        notes = "Target tidak ditemukan pada hasil organik yang terlihat dan terverifikasi."
    return {
        "status": status,
        "organic_count": organic_count,
        "position": target_position,
        "matched_url": matched_url,
        "confidence": round(model_confidence, 4),
        "notes": notes,
    }
