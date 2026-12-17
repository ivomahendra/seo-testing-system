# SEO Testing System

Aplikasi lokal untuk observasi visibilitas artikel di Google Search dan pengecekan teknis halaman website.

**Status:** Phase 1 selesai; Phase 2 (SQLite persistence dan laporan TXT) sedang divalidasi. Pengambilan hasil Google dan browser QA belum diimplementasikan.

## Fitur saat ini

- Validasi CSV artikel (satu keyword utama per artikel).
- CLI untuk inisialisasi SQLite dan membuat run manual.
- Penyimpanan snapshot artikel, metadata run, observasi pencarian, dan hasil page QA.
- Laporan TXT per run dengan zona waktu tampilan yang dapat dipilih.
- Test otomatis dan lint.

## Kebutuhan

- Python 3.12+
- Linux (dikembangkan dan diuji pada Linux)
- Git

Playwright + Chromium akan ditambahkan pada Phase 4. Belum diperlukan untuk Phase 1–3.

## Instalasi development

```bash
git clone https://github.com/ivomahendra/seo-testing-system.git
cd seo-testing-system
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

## Validasi CSV

```bash
seo-test validate --input data/articles.example.csv
```

Format CSV:

```csv
id,title,url,keyword
artikel-001,"Judul artikel",https://contoh.com/artikel,"keyword utama"
```

Kolom wajib: `id`, `title`, `url`, `keyword`. ID harus unik. URL harus HTTP atau HTTPS. Field wajib tidak boleh kosong.

## Menyiapkan database dan run

```bash
seo-test init-db --db data/seo_testing.db
seo-test create-run --input data/articles.portfolio.csv --db data/seo_testing.db
```

Perintah `create-run` menghasilkan ID run otomatis dan menyimpan daftar artikel sebagai snapshot agar laporan historis tidak berubah ketika metadata CSV diperbarui. ID run dapat ditentukan dengan `--run-id`. Batas halaman SERP dapat diatur dengan `--pages` (1–10).

## Membuat laporan TXT

```bash
seo-test report --db data/seo_testing.db --run-id RUN_ID
```

Secara default laporan disimpan ke `reports/RUN_ID.txt` dan menggunakan zona waktu `Asia/Jakarta`. Gunakan `--output` atau `--timezone` untuk mengubahnya.

Pada Phase 2, laporan dapat dibuat meskipun belum ada observasi pencarian atau page QA; bagian tersebut akan ditandai belum tersedia. Pembuatan laporan tidak otomatis menutup run: status tetap `RUNNING` sampai workflow pengujian benar-benar selesai pada fase integrasi.

Database dan hasil pengujian bersifat lokal; jangan commit file database atau laporan.

## Test dan lint

```bash
pytest
ruff check .
```

## Batasan pengukuran

Hasil pencarian adalah observasi pada waktu dan konfigurasi tertentu, bukan peringkat universal. `NOT_FOUND_IN_SCOPE` tidak sama dengan `NOT_INDEXED`. Pengambilan hasil Google harus mematuhi ketentuan yang berlaku; sistem wajib berhenti saat CAPTCHA atau pemblokiran dan tidak menyediakan mekanisme bypass. Jika otomatisasi tidak diizinkan, gunakan alur input hasil secara manual.

Page QA terpisah dari status indexing. Sistem tidak mensimulasikan kunjungan atau dwell time untuk memanipulasi metrik.
