# SEO Testing System

Aplikasi lokal untuk observasi visibilitas artikel di Google Search dan pengecekan teknis halaman website.

**Status:** Phase 1–2 selesai; Phase 3 menyediakan antrean SERP berurutan dengan konfirmasi manusia dan jeda pemeriksaan yang dapat dikonfigurasi. Phase 4 menyediakan page QA berbasis Playwright.

## Fitur saat ini

- Validasi CSV artikel (satu keyword utama per artikel).
- CLI untuk inisialisasi SQLite dan membuat run manual.
- Penyimpanan snapshot artikel, metadata run, observasi pencarian, dan hasil page QA.
- Pembuatan tiga query per artikel: exact title, URL diagnostic, dan primary keyword.
- Human-assisted SERP capture melalui browser default; tidak melakukan scraping Google.
- Penyimpanan setiap observasi segera dan resume dengan melewati query yang sudah tersimpan.
- Pencocokan URL konservatif agar URL berbeda tidak salah dianggap sebagai target.
- Laporan TXT per run dengan zona waktu tampilan yang dapat dipilih.
- Test otomatis dan lint.

## Kebutuhan

- Python 3.12+
- Linux (dikembangkan dan diuji pada Linux)
- Git

Playwright + Chromium untuk page QA direncanakan pada Phase 4. Phase 3 menggunakan browser default dan tidak memerlukan Playwright.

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

## Mengumpulkan observasi SERP secara manual

```bash
seo-test search-run --db data/seo_testing.db --run-id RUN_ID
```

Untuk setiap artikel, aplikasi menyiapkan tiga query dan membuka Google Indonesia di browser default. Periksa hasil organik secara manual, lalu masukkan status, jumlah halaman dan listing organik yang benar-benar diperiksa, serta posisi dan URL jika target ditemukan.

- Gunakan maksimal jumlah halaman yang ditetapkan pada run (1–10).
- Jangan hitung iklan atau modul non-organik sebagai posisi organik.
- Jika CAPTCHA atau access denied muncul, hentikan pemeriksaan dan pilih status BLOCKED.
- Jika URL hasil berbeda dari URL target, aplikasi tidak akan menghitungnya sebagai FOUND; observasi menjadi INCONCLUSIVE.
- URL diagnostic adalah petunjuk kemunculan URL, bukan pengukuran ranking keyword.
- Gunakan `q` pada prompt mana pun untuk menghentikan sementara proses. Observasi yang telah tersimpan tetap aman.
- Jalankan kembali `search-run` dengan run ID yang sama untuk melanjutkan; pasangan artikel/query yang sudah tersimpan akan dilewati.
- Gunakan `--no-open` jika ingin membuka URL pencarian sendiri.

Contoh:

```bash
seo-test search-run --db data/seo_testing.db --run-id RUN_ID --no-open
```

## Membuat laporan TXT

```bash
seo-test report --db data/seo_testing.db --run-id RUN_ID
```

Secara default laporan disimpan ke `reports/RUN_ID.txt` dan menggunakan zona waktu `Asia/Jakarta`. Gunakan `--output` atau `--timezone` untuk mengubahnya.

Pembuatan laporan tidak otomatis menutup run: status tetap `RUNNING` sampai workflow pengujian benar-benar selesai pada fase integrasi.

Database dan hasil pengujian bersifat lokal; jangan commit file database atau laporan.

## Test dan lint

```bash
pytest
ruff check .
```

## Batasan pengukuran

Hasil pencarian adalah observasi pada waktu dan konfigurasi tertentu, bukan peringkat universal. Parameter locale Indonesia tidak menghilangkan variasi lokasi, personalisasi, atau data center. `NOT_FOUND_IN_SCOPE` tidak sama dengan `NOT_INDEXED`. Sistem tidak melakukan scraping Google dan tidak menyediakan mekanisme bypass CAPTCHA atau pemblokiran.

Page QA terpisah dari status indexing. Sistem tidak mensimulasikan kunjungan atau dwell time untuk memanipulasi metrik.
