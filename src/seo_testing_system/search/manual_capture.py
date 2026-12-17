"""Interactive, human-assisted SERP observation and persistence."""

import webbrowser
from collections.abc import Callable

from seo_testing_system.models import ObservationStatus, QueryType, SearchObservation
from seo_testing_system.search.query_builder import build_article_queries
from seo_testing_system.search.search_url import build_google_search_url
from seo_testing_system.search.url_matcher import urls_match
from seo_testing_system.storage.repository import load_run_report_data, save_search_observation

Input = Callable[[str], str]
Output = Callable[[str], None]


def _ask_int(
    prompt: str,
    minimum: int = 0,
    maximum: int | None = None,
    input_fn: Input = input,
    output_fn: Output = print,
) -> int:
    while True:
        raw = input_fn(prompt).strip()
        try:
            value = int(raw)
        except ValueError:
            output_fn("Masukkan bilangan bulat yang valid.")
            continue
        if value < minimum or (maximum is not None and value > maximum):
            limit = f" sampai {maximum}" if maximum is not None else " atau lebih"
            output_fn(f"Nilai harus {minimum}{limit}.")
            continue
        return value


def _capture_one(
    article_id: str,
    article_url: str,
    query_type: QueryType,
    query_text: str,
    scope: int,
    input_fn: Input,
    output_fn: Output,
) -> tuple[SearchObservation, str | None] | None:
    choices = {
        "f": ObservationStatus.FOUND,
        "n": ObservationStatus.NOT_FOUND_IN_SCOPE,
        "b": ObservationStatus.BLOCKED,
        "i": ObservationStatus.INCONCLUSIVE,
    }
    while True:
        prompt = "Status [f=found, n=tidak ditemukan, b=blocked, i=inkonklusif, q=berhenti]: "
        choice = input_fn(prompt).strip().lower()
        if choice == "q":
            return None
        if choice in choices:
            status = choices[choice]
            break
        output_fn("Pilihan tidak dikenal.")

    min_pages = (
        1
        if status in {ObservationStatus.FOUND, ObservationStatus.NOT_FOUND_IN_SCOPE}
        else 0
    )
    pages = _ask_int(
        f"Jumlah halaman yang benar-benar diperiksa ({min_pages}-{scope}): ",
        min_pages,
        scope,
        input_fn,
        output_fn,
    )
    organic = _ask_int(
        "Jumlah listing organik yang benar-benar diperiksa: ",
        input_fn=input_fn,
        output_fn=output_fn,
    )
    position = page = None
    matched_url = None
    notes = input_fn("Catatan (opsional): ").strip() or None

    if status == ObservationStatus.FOUND:
        page = _ask_int(
            f"Halaman target (1-{pages}): ", 1, pages, input_fn, output_fn
        )
        position = _ask_int(
            "Posisi absolut di antara listing organik (mulai 1): ",
            1,
            input_fn=input_fn,
            output_fn=output_fn,
        )
        while organic < position:
            organic = _ask_int(
                f"Jumlah listing organik harus minimal {position}: ",
                position,
                input_fn=input_fn,
                output_fn=output_fn,
            )
        candidate_url = input_fn("URL hasil yang ditemukan: ").strip()
        if not candidate_url:
            raise ValueError("URL hasil wajib diisi untuk status FOUND.")
        if not urls_match(article_url, candidate_url):
            status = ObservationStatus.INCONCLUSIVE
            notes = (
                "URL kandidat berbeda dari URL target; tidak dihitung sebagai FOUND. "
                f"Kandidat: {candidate_url}. " + (notes or "")
            ).strip()
            position = page = None
        else:
            matched_url = candidate_url
        if query_type == QueryType.URL_DIAGNOSTIC:
            extra = "URL diagnostic adalah petunjuk kemunculan, bukan pengukuran ranking keyword."
            notes = f"{notes}; {extra}" if notes else extra

    observation = SearchObservation(
        article_id=article_id,
        query_type=query_type,
        query_text=query_text,
        status=status,
        pages_inspected=pages,
        organic_results_inspected=organic,
        target_position=position,
        target_page=page,
        matched_url=matched_url,
    )
    return observation, notes


def run_manual_capture(
    database_path: str,
    run_id: str,
    *,
    open_browser: bool = True,
    input_fn: Input = input,
    output_fn: Output = print,
) -> tuple[int, bool]:
    """Capture remaining query observations; each completed query is saved immediately."""
    data = load_run_report_data(database_path, run_id)
    run = data["run"]
    if run["status"] != "RUNNING":
        raise ValueError(f"Run harus berstatus RUNNING, bukan {run['status']}.")
    scope = int(run["search_scope_pages"])
    completed = {
        (item["article_id"], item["query_type"])
        for item in data["search_observations"]
    }
    saved = 0

    for article in data["articles"]:
        for query_type, query_text in build_article_queries(article):
            if (article["id"], query_type.value) in completed:
                continue
            search_url = build_google_search_url(query_text, run["locale"])
            output_fn("\\n" + "=" * 68)
            output_fn(f"Artikel : {article['title']} ({article['id']})")
            output_fn(f"Jenis   : {query_type.value}")
            output_fn(f"Query   : {query_text}")
            output_fn(f"URL     : {search_url}")
            output_fn(f"Cakupan : maksimal {scope} halaman")
            output_fn("Periksa listing organik saja; jangan hitung iklan atau modul non-organik.")
            output_fn("Jika CAPTCHA/access denied muncul, hentikan dan pilih BLOCKED.")
            if open_browser:
                try:
                    webbrowser.open(search_url, new=2)
                except webbrowser.Error as exc:
                    output_fn(f"Browser tidak dapat dibuka otomatis: {exc}")
            captured = _capture_one(
                article["id"], article["url"], query_type, query_text, scope, input_fn, output_fn
            )
            if captured is None:
                return saved, True
            observation, notes = captured
            save_search_observation(database_path, run_id, observation, notes=notes)
            saved += 1
            output_fn("Observasi tersimpan.")
    return saved, False
