# SEO Testing System

Aplikasi lokal untuk observasi visibilitas artikel di Google Search dan pengecekan teknis halaman website.

**Status:** Fondasi proyek sedang dibangun. Fitur pengambilan hasil Google belum diimplementasikan.

## Fitur fondasi

- Validasi CSV artikel (satu keyword utama per artikel).
- CLI lokal untuk validasi input dan inisialisasi SQLite.
- Model data dan status pengamatan.
- Skema SQLite awal untuk artikel, sesi pengujian, hasil pencarian, dan page QA.
- Test otomatis dan konfigurasi lint.

## Kebutuhan

- Python 3.12+
- Fedora/Linux
- Git

Playwright + Chromium akan ditambahkan saat tahap page QA. Belum diperlukan untuk menjalankan fondasi ini.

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

## Inisialisasi database

```bash
seo-test init-db --db data/seo_testing.db
```

Database dan hasil pengujian bersifat lokal; jangan commit file database atau laporan.

## Test dan lint

```bash
pytest
ruff check .
```

## Batasan pengukuran

Hasil pencarian adalah observasi pada waktu dan konfigurasi tertentu, bukan peringkat universal. `NOT_FOUND_IN_SCOPE` tidak sama dengan `NOT_INDEXED`. Pengambilan hasil Google harus mematuhi ketentuan yang berlaku; sistem wajib berhenti saat CAPTCHA atau pemblokiran dan tidak menyediakan mekanisme bypass. Jika otomatisasi tidak diizinkan, gunakan alur input hasil secara manual.

Page QA terpisah dari status indexing. Sistem tidak mensimulasikan kunjungan atau dwell time untuk memanipulasi metrik.
