from seo_testing_system.browser.page_qa import _SNAPSHOT_SCRIPT


def test_snapshot_script_extracts_article_metadata_and_content_signals():
    assert "document.querySelector('article')" in _SNAPSHOT_SCRIPT
    assert 'meta[name="description"]' in _SNAPSHOT_SCRIPT
    assert 'link[rel="canonical"]' in _SNAPSHOT_SCRIPT
    assert "querySelectorAll('img')" in _SNAPSHOT_SCRIPT
    assert "querySelectorAll('a[href]')" in _SNAPSHOT_SCRIPT
