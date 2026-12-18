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
must reflect visual certainty, not relevance. CAPTCHA, unusual traffic, or access-denied
screens must be page_type CAPTCHA. Do not estimate results below the screenshot."""


def normalize_text(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", value.casefold())


def _parse_model_json(content: str) -> dict:
    cleaned = content.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned)
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("Respons VLM tidak berisi objek JSON.")
    value = json.loads(cleaned[start : end + 1])
    if not isinstance(value, dict):
        raise ValueError("Respons VLM bukan objek JSON.")
    return value


def analyze_screenshot(
    image_path: str | Path, ocr_text: str, *,
    model: str = "qwen3-vl:4b",
    ollama_url: str = "http://127.0.0.1:11434",
    timeout_seconds: int = 240,
) -> dict:
    """Ask the local Ollama VLM to classify visible SERP blocks."""
    image = base64.b64encode(Path(image_path).read_bytes()).decode("ascii")
    payload = {
        "model": model, "stream": False, "format": "json",
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": "Analyze this screenshot. OCR text follows:\n" + ocr_text[:16000],
             "images": [image]},
        ],
        "options": {"temperature": 0},
    }
    request = urllib.request.Request(
        ollama_url.rstrip("/") + "/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"}, method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout_seconds) as response:
            body = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Tidak dapat menganalisis screenshot melalui Ollama lokal: {exc}") from exc
    return _parse_model_json(body.get("message", {}).get("content", ""))


def _display_url(value: str) -> str:
    """Convert a visible Google breadcrumb such as 'host › path › slug' to a URL."""
    value = value.strip().rstrip("… .")
    if "://" in value:
        return value
    parts = re.split(r"\s*[›»→]\s*", value)
    if len(parts) > 1:
        host = parts[0].strip().removeprefix("www.")
        if "." in host:
            return "https://" + host + "/" + "/".join(part.strip("/") for part in parts[1:])
    return "https://" + value.lstrip("/")


def _ocr_supports_result(result: dict, ocr_text: str) -> bool:
    title = normalize_text(str(result.get("title", "")))
    recognized = normalize_text(ocr_text)
    title_ok = len(title) >= 8 and title in recognized
    visible_url = str(result.get("visible_url", "")).strip()
    if not visible_url:
        return title_ok
    parsed = urlsplit(_display_url(visible_url))
    host = normalize_text(parsed.hostname or "")
    path_tokens = [normalize_text(part) for part in parsed.path.split("/") if len(part) > 2]
    url_ok = bool(host) and host in recognized and all(token in recognized for token in path_tokens)
    return title_ok and url_ok


def evaluate_serp_analysis(
    analysis: dict, ocr_text: str, target_url: str, *,
    minimum_confidence: float = 0.75, measure_position: bool = True,
) -> dict:
    """Convert model suggestions into an observation without trusting model ranks."""
    if analysis.get("page_type") == "CAPTCHA":
        return {"status": ObservationStatus.BLOCKED, "organic_count": 0, "position": None,
                "matched_url": None, "confidence": 1.0,
                "notes": "CAPTCHA/access-denied terdeteksi; observasi dihentikan."}
    results = analysis.get("results")
    if (analysis.get("page_type") != "SERP" or not isinstance(results, list)
            or not results or analysis.get("complete") is not True):
        return {"status": ObservationStatus.INCONCLUSIVE, "organic_count": 0,
                "position": None, "matched_url": None, "confidence": 0.0,
                "notes": "Screenshot bukan SERP lengkap atau struktur hasil tidak dapat dipastikan."}

    organic_count = 0
    uncertain_before_target = False
    target_position = None
    matched_url = None
    confidence_values = []
    uncertain = False
    for item in results:
        if not isinstance(item, dict):
            uncertain = True
            if target_position is None:
                uncertain_before_target = True
            continue
        try:
            confidence = min(1.0, max(0.0, float(item.get("confidence", 0))))
        except (TypeError, ValueError):
            confidence = 0.0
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
            candidate = str(item.get("visible_url", "")).strip()
            try:
                exact_match = bool(candidate) and urls_match(target_url, _display_url(candidate))
            except ValueError:
                exact_match = False
            if exact_match and target_position is None:
                target_position = organic_count
                matched_url = _display_url(candidate)

    average_confidence = (
        sum(confidence_values) / len(confidence_values) if confidence_values else 0.0
    )
    if target_position is not None and not uncertain_before_target:
        status = ObservationStatus.FOUND
        notes = "Target URL cocok dengan breadcrumb/URL yang terlihat dan didukung OCR."
    elif target_position is not None or uncertain:
        status = ObservationStatus.INCONCLUSIVE
        notes = "Ada hasil sebelum target atau klasifikasi visual yang tidak terverifikasi OCR."
        target_position = None
        matched_url = None
    else:
        status = ObservationStatus.NOT_FOUND_IN_SCOPE
        notes = "Target tidak ditemukan pada hasil organik yang terlihat dan terverifikasi."
    if not measure_position and status == ObservationStatus.FOUND:
        target_position = None
        notes += " URL diagnostic hanya menjadi petunjuk kemunculan, bukan ranking keyword."
    return {"status": status, "organic_count": organic_count, "position": target_position,
            "matched_url": matched_url, "confidence": round(average_confidence, 4),
            "notes": notes}
