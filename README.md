# SEO Testing System

Sistem lokal untuk mengamati visibilitas artikel di Google Search menggunakan Chromium Guest, screenshot, Tesseract OCR, dan Qwen3-VL lokal. Sistem juga menyediakan Page QA untuk artikel milik sendiri atau website yang secara eksplisit memberi izin.

## Alur SERP visual

1. Program menyiapkan query exact title, URL diagnostic, dan primary keyword.
2. Program membuka Chromium dalam Guest session dengan profil sementara.
3. Operator mengetik query yang ditampilkan secara manual di browser.
4. Program memeriksa URL tab untuk memastikan query yang dibuka sesuai. Program tidak membaca DOM/HTML SERP.
5. Screenshot diambil otomatis setelah hasil tampil. Jika target belum ditemukan, operator dapat berpindah ke halaman hasil berikutnya secara manual; program menangkap screenshot berikutnya.
6. Tesseract OCR membaca teks screenshot. Qwen3-VL 4B lokal membantu mengklasifikasikan hasil organik, iklan, dan modul SERP.
7. Python memvalidasi bukti OCR, mencocokkan URL, menghitung posisi organik, dan menyimpan hasil beserta screenshot.
8. Chromium ditutup dan profil Guest sementara dihapus.

**Batas kepatuhan:** Program tidak memakai Google Search API, Search Console API, SERP API, tidak mengirim kueri otomatis, tidak mengklik pagination, tidak membaca DOM/HTML SERP, dan tidak melewati CAPTCHA atau pembatasan. Operator harus memulai pencarian dan perpindahan halaman secara manual. Jika CAPTCHA/access denied terdeteksi, status menjadi BLOCKED dan proses berhenti.

Guest session menghapus profil lokal sementara, tetapi tidak menghapus log server atau riwayat sisi Google dan tidak menjamin SERP netral. IP, lokasi jaringan, bahasa, dan data center dapat memengaruhi hasil.

## Teknologi dan prasyarat

- Python 3.12+
- SQLite
- Playwright + Chromium
- Tesseract OCR dengan bahasa Indonesia dan Inggris
- Ollama lokal dengan model qwen3-vl:4b
- pytest dan Ruff

Ranking tidak pernah diambil dari angka yang ditebak model. Python menghitung posisi hanya dari listing organik yang klasifikasinya cukup yakin dan didukung OCR. Jika bukti visual/URL tidak cukup, hasilnya INCONCLUSIVE. URL diagnostic hanya petunjuk kemunculan, bukan ranking keyword.

## Instalasi Arch Linux

Pasang paket sistem:

~~~bash
sudo pacman -S --needed python python-pip tesseract tesseract-data-eng tesseract-data-ind
~~~

Buat environment dan pasang aplikasi:

~~~bash
cd ~/seo-testing-system
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e ".[dev,browser]"
playwright install chromium
~~~

Pastikan Ollama aktif dan model tersedia:

~~~bash
ollama --version
ollama list
ollama pull qwen3-vl:4b
~~~

Model default diakses melalui http://127.0.0.1:11434. Tidak diperlukan model embedding atau model coding tambahan.

Periksa prasyarat:

~~~bash
tesseract --list-langs
ollama list
seo-test --version
~~~

Daftar bahasa Tesseract harus memuat eng dan ind.

## Menyiapkan artikel dan run

CSV UTF-8 harus memiliki kolom id, title, url, dan keyword. Setiap artikel hanya memiliki satu primary keyword.

~~~bash
seo-test validate --input data/articles.example.csv
seo-test init-db --db data/seo_testing.db
seo-test create-run --input data/articles.example.csv --db data/seo_testing.db
~~~

Salin ID run yang ditampilkan. Run menyimpan snapshot artikel dan konfigurasi pencarian.

## Menjalankan observasi SERP

~~~bash
seo-test search-run --db data/seo_testing.db --run-id RUN_ID
~~~

Chromium Guest akan terbuka. Untuk setiap query, ketik query yang ditampilkan secara manual di address bar dan tekan Enter. Program menunggu SERP yang cocok lalu mengambil screenshot. Jika target belum ditemukan, operator dapat membuka halaman berikutnya secara manual lalu menekan Enter di terminal. Tekan q pada prompt terminal untuk menjeda.

Opsi:

~~~bash
seo-test search-run --db data/seo_testing.db --run-id RUN_ID \
  --browser-timeout-seconds 600 \
  --model qwen3-vl:4b \
  --ollama-url http://127.0.0.1:11434 \
  --evidence-dir data/evidence
~~~

Batas halaman maksimum ditentukan saat create-run melalui opsi --pages (1–10, default 10). Program menyimpan halaman yang benar-benar diamati. Query yang telah tersimpan akan dilewati saat run dilanjutkan.

Jika OCR atau Ollama gagal, query tersebut tidak diberi ranking palsu. Hasil query sebelumnya tetap tersimpan. CAPTCHA/access denied disimpan sebagai BLOCKED dan menghentikan proses tanpa retry. Run yang sudah memiliki observasi BLOCKED tidak dapat dilanjutkan; buat run baru setelah akses Google pulih.

## Page QA dan workflow

Page QA hanya membuka URL artikel yang diberikan dan harus dibatasi pada website milik sendiri atau yang secara eksplisit mengizinkan pemeriksaan.

~~~bash
seo-test page-qa --db data/seo_testing.db --run-id RUN_ID
seo-test workflow --db data/seo_testing.db --run-id RUN_ID
~~~

Workflow melanjutkan query yang belum selesai, menjalankan Page QA setelah seluruh query tercatat, lalu membuat laporan. Jika Page QA mengalami PAGE_ERROR (misalnya gangguan browser atau jaringan), run tetap RUNNING dan dapat dilanjutkan; percobaan terbaru akan diulang saat workflow dijalankan kembali. Riwayat percobaan sebelumnya tetap tersimpan. Hasil FAIL dan INCONCLUSIVE tetap dicatat sebagai hasil pemeriksaan, bukan error eksekusi yang otomatis diulang. Opsi --headed dan --timeout-ms tersedia untuk Page QA; opsi --model, --ollama-url, --browser-timeout-seconds, dan --evidence-dir tersedia untuk SERP.

## Laporan dan bukti

~~~bash
seo-test report --db data/seo_testing.db --run-id RUN_ID
~~~

Laporan TXT disimpan di reports/. Database, screenshot, OCR, dan laporan bersifat lokal dan tidak boleh di-commit. Database menyimpan path screenshot, confidence, OCR text, analisis VLM, waktu observasi, dan status.

## Pengujian

~~~bash
pytest
ruff check .
~~~

CI menggunakan fixture dan mock lokal. CI tidak melakukan pencarian Google langsung dan tidak memerlukan server Ollama.

## Interpretasi hasil

- FOUND: URL target terlihat dan cocok dengan bukti screenshot/OCR.
- NOT_FOUND_IN_SCOPE: target tidak terlihat pada halaman yang benar-benar diperiksa; bukan bukti NOT_INDEXED.
- INCONCLUSIVE: OCR, klasifikasi visual, atau URL tidak cukup meyakinkan.
- BLOCKED: CAPTCHA atau pembatasan akses terdeteksi.
- URL_DIAGNOSTIC: petunjuk kemunculan URL, bukan ranking keyword.
- Page QA PASS/FAIL adalah pemeriksaan teknis halaman dan tidak membuktikan indexing.

SERP dapat berbeda karena waktu, IP, lokasi, bahasa, dan personalisasi. Confidence bukan jaminan kebenaran; screenshot disimpan sebagai bukti untuk pemeriksaan manual.
