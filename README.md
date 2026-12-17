# SEO Testing System

Aplikasi lokal untuk observasi visibilitas artikel di Google Search dan pengecekan teknis halaman website.

**Status:** Phase 1–3 telah diimplementasikan dan diuji lokal pada alur sampel. Phase 4 article page QA telah diuji dengan Chromium pada 18 artikel (18 PASS). Integrasi alur end-to-end masih menjadi pekerjaan berikutnya.

## Fitur saat ini

- Validasi CSV artikel (satu keyword utama per artikel).
- CLI untuk inisialisasi SQLite dan membuat run manual.
- Penyimpanan snapshot artikel, metadata run, observasi pencarian, dan hasil page QA.
- Pembuatan tiga query per artikel: exact title, URL diagnostic, dan primary keyword.
- Human-assisted SERP capture berurutan melalui browser default; tidak melakukan scraping Google.
- Penyimpanan setiap observasi segera, progres query, jeda pemeriksaan yang dapat dikonfigurasi, dan resume dengan melewati query yang sudah tersimpan.
- Pencocokan URL konservatif agar URL berbeda tidak salah dianggap sebagai target.
- Laporan TXT per run dengan zona waktu tampilan yang dapat dipilih.
- Playwright page QA untuk URL artikel milik sendiri/yang diizinkan, memakai konteks browser sementara per artikel.
- Analisis title, meta description, canonical, heading, jumlah kata, estimasi waktu baca, keyword, tautan, dan gambar.
- Test otomatis dan lint.

## Kebutuhan

- Python 3.12+
- Linux (dikembangkan dan diuji pada Linux)
- Git

Playwright + Chromium bersifat opsional untuk page QA. Phase 3 menggunakan browser default dan tidak memerlukan Playwright.

## Instalasi development

```bash
git clone https://github.com/ivomahendra/seo-testing-system.git
cd seo-testing-system
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev,browser]"
playwright install chromium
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
- Gunakan `q` pada prompt mana pun untuk menghentikan sementara proses dengan aman. Observasi yang telah tersimpan tetap aman.
- Jalankan kembali perintah yang sama untuk melanjutkan; pasangan artikel/query yang sudah tersimpan akan dilewati.
- Gunakan `--no-open` jika ingin membuka URL pencarian sendiri.
- Secara default, aplikasi memberi waktu pemeriksaan 30 detik per query. Atur dengan `--delay-seconds` (0–3600); waktu ini untuk pemeriksaan manual yang sungguh dilakukan, bukan simulasi engagement.

Contoh:

```bash
seo-test search-run --db data/seo_testing.db --run-id RUN_ID --no-open --delay-seconds 30
```

## Pemeriksaan halaman dan analisis artikel

Pastikan run sudah dibuat dan berisi URL artikel milik sendiri atau website yang secara eksplisit mengizinkan pemeriksaan. Pasang ekstra browser seperti pada bagian instalasi, lalu jalankan:

```bash
seo-test page-qa --db data/seo_testing.db --run-id RUN_ID
```

Secara default Chromium berjalan headless. Gunakan `--headed` untuk melihat browser dan `--timeout-ms 45000` untuk mengubah timeout navigasi.

Untuk setiap artikel, sistem membuat konteks Chromium non-persisten yang baru, membuka URL dari snapshot run, membaca konten utama, lalu menutup konteks tersebut. Cookie dan storage lokal konteks dibuang saat ditutup. Ini tidak menghapus log server atau jejak yang disimpan layanan eksternal.

Analisis mencakup:
- Page title, meta description, canonical, jumlah H1, dan outline heading H1–H3.
- Jumlah kata dan estimasi waktu baca (200 kata/menit).
- Kemunculan keyword utama pada konten utama.
- Jumlah internal link dan external link.
- Jumlah gambar, gambar tanpa alt, dan gambar yang gagal dimuat.
- Temuan disimpan sebagai metrik; teks lengkap artikel tidak disimpan.

Estimasi waktu baca adalah karakteristik panjang konten, bukan waktu tunggu browser. Sistem tidak menyimulasikan kunjungan, scrolling, atau dwell time. Page QA hanya membuka URL artikel yang diberikan; fitur ini tidak mengambil atau melakukan scraping hasil Google.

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
