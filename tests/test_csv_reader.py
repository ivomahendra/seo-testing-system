import pytest

from seo_testing_system.input.csv_reader import CSVValidationError, load_articles


def write_csv(tmp_path, content):
    path = tmp_path / "articles.csv"
    path.write_text(content, encoding="utf-8")
    return path


def test_loads_valid_articles(tmp_path):
    path = write_csv(
        tmp_path,
        'id,title,url,keyword\na-1,"Judul artikel",https://example.com/a,"kata kunci"\n',
    )
    articles = load_articles(path)
    assert len(articles) == 1
    assert articles[0].id == "a-1"
    assert articles[0].keyword == "kata kunci"


@pytest.mark.parametrize(
    "content, message",
    [
        ("id,title,url\na,Judul,https://example.com\n", "Kolom wajib"),
        ("id,title,url,keyword\na,,https://example.com,kunci\n", "kosong"),
        (
            "id,title,url,keyword\na,Judul,ftp://example.com,kunci\n",
            "http:// atau https://",
        ),
        (
            "id,title,url,keyword\na,Judul,https://example.com:bad,kunci\n",
            "format URL tidak valid",
        ),
        (
            "id,title,url,keyword\na,Judul,https://example.com,kunci\na,Lain,https://example.com/b,kunci2\n",
            "duplikat",
        ),
    ],
)
def test_rejects_invalid_csv(tmp_path, content, message):
    path = write_csv(tmp_path, content)
    with pytest.raises(CSVValidationError, match=message):
        load_articles(path)


def test_strips_header_whitespace(tmp_path):
    path = write_csv(
        tmp_path,
        ' id , title , url , keyword \na-1,Judul,https://example.com,kunci\n',
    )
    assert load_articles(path)[0].id == "a-1"


def test_rejects_empty_csv(tmp_path):
    path = write_csv(tmp_path, "id,title,url,keyword\n")
    with pytest.raises(CSVValidationError, match="tidak berisi artikel"):
        load_articles(path)
