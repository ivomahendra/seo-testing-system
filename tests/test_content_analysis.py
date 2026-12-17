from seo_testing_system.browser.content_analysis import analyze_page_snapshot


def test_analyze_page_snapshot_collects_content_and_seo_signals():
    snapshot = {
        "title": "Panduan Ollama",
        "meta_description": "Belajar menjalankan Ollama secara lokal.",
        "canonical_url": "https://example.com/ollama/",
        "main_text": "Ollama menjalankan model lokal. Ollama membantu eksperimen AI.",
        "headings": ["h1: Panduan Ollama", "h2: Instalasi"],
        "heading_tags": ["h1", "h2"],
        "images": [{"alt": "Logo Ollama"}, {"alt": "", "broken": True}],
        "links": ["https://example.com/related/", "https://other.test/page"],
    }
    result = analyze_page_snapshot(snapshot, "https://example.com/ollama/", "Ollama")
    assert result.h1_count == 1
    assert result.word_count == 8
    assert result.estimated_reading_minutes == 1
    assert result.image_count == 2
    assert result.images_broken == 1
    assert result.images_missing_alt == 1
    assert result.internal_link_count == 1
    assert result.external_link_count == 1
    assert result.keyword_occurrences == 2
    assert "IMAGES_WITHOUT_ALT" in result.findings
    assert "BROKEN_IMAGES" in result.findings


def test_analysis_reports_missing_metadata_and_content():
    result = analyze_page_snapshot({}, "https://example.com/post/", "keyword")
    assert not result.content_detected
    assert result.word_count == 0
    assert result.estimated_reading_minutes == 0
    assert {
        "PAGE_TITLE_MISSING", "META_DESCRIPTION_MISSING", "H1_MISSING",
        "MAIN_CONTENT_MISSING", "PRIMARY_KEYWORD_NOT_FOUND_IN_MAIN_CONTENT",
    } <= set(result.findings)


def test_analysis_does_not_flag_canonical_with_matching_host():
    snapshot = {
        "title": "Title", "canonical_url": "https://www.example.com/post/",
        "main_text": "A short article.", "headings": [], "heading_tags": [],
        "images": [], "links": [],
    }
    result = analyze_page_snapshot(snapshot, "https://example.com/post/", "short")
    assert "CANONICAL_HOST_DIFFERS_FROM_TARGET" not in result.findings
