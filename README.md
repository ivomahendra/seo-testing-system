# SEO Testing System

Aplikasi lokal untuk observasi visibilitas artikel di Google Search dan pengecekan teknis halaman website.

**Status:** Implementasi MVP Phase 1–5 tersedia. Pengujian browser terkontrol dijalankan melalui fixture lokal di CI; verifikasi rilis akhir tetap menjadi tahap terpisah setelah implementasi selesai.

## Fitur saat ini

- Validasi CSV artikel (satu keyword utama per artikel).
- CLI untuk inisialisasi SQLite dan membuat run manual.
- Penyimpanan snapshot artikel, metadata run, konfigurasi pencarian aktual, metadata lingkungan non-identifying, URL query yang benar-benar dibuka, observasi pencarian, dan hasil page QA.
- Pembuatan tiga query per artikel: exact title, URL diagnostic, dan primary keyword.
- Human-assisted SERP capture berurutan melalui browser default; tidak melakukan scraping Google.
- Penyimpanan setiap observasi segera, progres query, jeda pemeriksaan yang dapat dikonfigurasi, dan resume dengan melewati query yang sudah tersimpan.
- Pencocokan URL konservatif agar URL berbeda tidak salah dianggap sebagai target.
- Laporan TXT per run dengan zona waktu tampilan yang dapat dipilih.
- Playwright page QA untuk URL artikel milik sendiri/yang diizinkan, memakai konteks browser sementara per artikel.
- Analisis title, meta description, canonical, heading, jumlah kata, estimasi waktu baca, keyword, tautan, dan gambar.
- Pencatatan document readiness, uncaught runtime errors, console errors, dan dimensi viewport desktop sebagai temuan.
- Satu perintah workflow untuk menggabungkan seluruh tahapan dan melanjutkan run yang terjeda.
- Resume page QA dengan melewati artikel yang hasilnya sudah tersimpan.
- Laporan membedakan FOUND, NOT_FOUND_IN_SCOPE, BLOCKED, INCONCLUSIVE, PASS, FAIL, dan PAGE_ERROR.
- Test otomatis dan lint; browser integration test menggunakan server fixture lokal.

## Kebutuhan

- Python 3.12+
- Linux (dikembangkan dan diuji pada Linux)
- Git
- Playwright + Chromium untuk page QA dan browser integration tests.

## Menyiapkan Fedora

Pada Fedora, pasang Python, pip, dan Git melalui DNF:

```bash
sudo dnf install python3 python3-pip git
python3 --version
```

Pastikan Python yang dipanggil adalah versi 3.12 atau lebih baru. Setelah itu lanjutkan instalasi development di bawah ini. Perintah instalasi project menggunakan virtual environment sehingga dependensi aplikasi tidak dipasang ke Python sistem.

Untuk page QA, unduh Chromium melalui `playwright install chromium`. Jika Chromium melaporkan shared library sistem yang belum tersedia, cari paket Fedora pemilik library tersebut dengan `dnf provides '*/nama-library.so'`, lalu pasang paket yang sesuai menggunakan DNF. Nama paket dependensi browser dapat berbeda antarversi Fedora.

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
- Status `document.readyState`, uncaught JavaScript page errors, dan pesan console error yang teramati.
- Ukuran viewport desktop yang digunakan (1365×900).
- Konfigurasi pencarian (domain, hl/gl, jumlah hasil per halaman, batas halaman), URL query, waktu observasi, dan metadata runtime (versi Python, OS, dan arsitektur) dicatat di database/laporan.
- Temuan disimpan sebagai metrik; teks lengkap artikel tidak disimpan.

Runtime/console errors dicatat sebagai temuan diagnostik dan tidak otomatis mengubah PASS menjadi FAIL apabila HTTP dan konten utama memenuhi pemeriksaan dasar. Status PASS bukan jaminan tidak ada bug visual atau fungsional; viewport hanya mencatat ukuran area browser, bukan melakukan visual regression testing.

Estimasi waktu baca adalah karakteristik panjang konten, bukan waktu tunggu browser. Sistem tidak menyimulasikan kunjungan, scrolling, atau dwell time. Page QA hanya membuka URL artikel yang diberikan; fitur ini tidak mengambil atau melakukan scraping hasil Google.

## Menjalankan workflow terpadu

Setelah membuat run, jalankan satu perintah berikut untuk mengerjakan seluruh alur:

```bash
seo-test workflow --db data/seo_testing.db --run-id RUN_ID
```

Workflow akan:
1. Melanjutkan observasi SERP yang belum tersimpan.
2. Jika proses dijeda dengan `q`, membuat laporan sementara dan mempertahankan status run sebagai `RUNNING`.
3. Setelah tiga query per artikel tercatat, menjalankan page QA untuk artikel yang belum memiliki hasil.
4. Melewati hasil page QA yang sudah tersimpan jika workflow dijalankan ulang.
5. Menandai run `COMPLETED` dan membuat laporan akhir setelah seluruh artikel memiliki hasil page QA.

Contoh opsi:

```bash
seo-test workflow --db data/seo_testing.db --run-id RUN_ID --delay-seconds 30
seo-test workflow --db data/seo_testing.db --run-id RUN_ID --headed --timeout-ms 45000
```

Gunakan `--no-open` jika ingin membuka URL SERP secara manual. Jika Chromium gagal diluncurkan, run tetap terbuka agar masalah dapat diperbaiki lalu workflow dilanjutkan. Hasil per artikel seperti `PAGE_ERROR` tetap dicatat dan tidak menghapus hasil artikel lain; status run `COMPLETED` berarti semua tahap telah dicoba dan dicatat, bukan berarti semua halaman berstatus PASS.

## Membuat laporan TXT

```bash
seo-test report --db data/seo_testing.db --run-id RUN_ID
```

Secara default laporan disimpan ke `reports/RUN_ID.txt` dan menggunakan zona waktu `Asia/Jakarta`. Gunakan `--output` atau `--timezone` untuk mengubahnya.

Pembuatan laporan manual tidak otomatis menutup run. Gunakan perintah `workflow` untuk menyelesaikan seluruh tahapan dan menetapkan status akhir.

Database dan hasil pengujian bersifat lokal; jangan commit file database atau laporan.

## Test dan lint

```bash
pytest
ruff check .
```

CI menginstal Playwright + Chromium dan menjalankan browser integration test terhadap HTTP fixture lokal; test tersebut tidak mengakses Google atau artikel publik.

## Batasan pengukuran

Hasil pencarian adalah observasi pada waktu dan konfigurasi tertentu, bukan peringkat universal. Laporan menyertakan konfigurasi aktual dan URL query untuk membantu audit/reproduksi, tetapi tidak dapat menghilangkan personalisasi atau variasi lokasi Google. Parameter locale Indonesia tidak menghilangkan variasi lokasi, personalisasi, atau data center. `NOT_FOUND_IN_SCOPE` tidak sama dengan `NOT_INDEXED`. Sistem tidak melakukan scraping Google dan tidak menyediakan mekanisme bypass CAPTCHA atau pemblokiran.

Page QA terpisah dari status indexing. Sistem tidak mensimulasikan kunjungan atau dwell time untuk memanipulasi metrik. Browser context yang dibuang hanya membersihkan cookie/storage lokal konteks; hal itu tidak menghapus log server atau riwayat layanan eksternal.
