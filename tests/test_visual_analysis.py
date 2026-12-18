from seo_testing_system.models import ObservationStatus
from seo_testing_system.search.vision_analyzer import evaluate_serp_analysis


def _result(title, url, organic=True, confidence=0.95):
    return {"title": title, "visible_url": url, "is_organic": organic,
            "confidence": confidence}


def test_target_position_counts_only_confident_organic_results():
    ocr = ("First Result https://first.test/a Sponsored Result https://ad.test/ "
           "Target Article https://example.com/post/")
    analysis = {"page_type": "SERP", "complete": True, "results": [
        _result("First Result", "https://first.test/a"),
        _result("Sponsored Result", "https://ad.test/", organic=False),
        _result("Target Article", "https://example.com/post/"),
    ]}
    result = evaluate_serp_analysis(analysis, ocr, "https://example.com/post/")
    assert result["status"] == ObservationStatus.FOUND
    assert result["position"] == 2
    assert result["organic_count"] == 2


def test_uncertain_result_before_target_makes_position_inconclusive():
    ocr = "Target Article https://example.com/post/"
    analysis = {"page_type": "SERP", "complete": True, "results": [
        _result("Uncertain Result", "https://other.test/"),
        _result("Target Article", "https://example.com/post/"),
    ]}
    analysis["results"][0]["is_organic"] = None
    result = evaluate_serp_analysis(analysis, ocr, "https://example.com/post/")
    assert result["status"] == ObservationStatus.INCONCLUSIVE
    assert result["position"] is None


def test_breadcrumb_url_can_be_matched_only_with_ocr_support():
    ocr = "Judul Artikel example.com blog post"
    analysis = {"page_type": "SERP", "complete": True,
        "results": [_result("Judul Artikel", "example.com › blog › post")]}
    result = evaluate_serp_analysis(analysis, ocr, "https://example.com/blog/post/")
    assert result["status"] == ObservationStatus.FOUND
    assert result["position"] == 1


def test_incomplete_or_empty_screenshot_is_inconclusive():
    assert evaluate_serp_analysis(
        {"page_type": "SERP", "complete": False, "results": []}, "", "https://example.com/"
    )["status"] == ObservationStatus.INCONCLUSIVE


def test_captcha_is_blocked():
    result = evaluate_serp_analysis({"page_type": "CAPTCHA"}, "", "https://example.com/")
    assert result["status"] == ObservationStatus.BLOCKED


def test_url_diagnostic_does_not_claim_a_keyword_rank():
    ocr = "Judul Artikel https://example.com/post/"
    analysis = {"page_type": "SERP", "complete": True,
        "results": [_result("Judul Artikel", "https://example.com/post/")]}
    result = evaluate_serp_analysis(
        analysis, ocr, "https://example.com/post/", measure_position=False
    )
    assert result["status"] == ObservationStatus.FOUND
    assert result["position"] is None
