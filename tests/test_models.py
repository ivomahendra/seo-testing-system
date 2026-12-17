import pytest

from seo_testing_system.models import ObservationStatus, QueryType, SearchObservation


def test_found_observation_requires_position():
    with pytest.raises(ValueError, match="wajib punya posisi"):
        SearchObservation(
            article_id="a1",
            query_type=QueryType.PRIMARY_KEYWORD,
            query_text="seo",
            status=ObservationStatus.FOUND,
        )


def test_found_observation_accepts_positive_position():
    item = SearchObservation(
        article_id="a1",
        query_type=QueryType.PRIMARY_KEYWORD,
        query_text="seo",
        status=ObservationStatus.FOUND,
        target_position=4,
        target_page=1,
    )
    assert item.target_position == 4
