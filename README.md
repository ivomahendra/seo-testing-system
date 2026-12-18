# Sistem Pengujian SEO

Aplikasi lokal untuk mengamati kemunculan artikel di Google Penelusuran melalui peramban Chromium dalam mode Tamu, tangkapan layar, pembacaan teks gambar, dan analisis visual menggunakan model Qwen3-VL yang berjalan melalui Ollama lokal. Aplikasi juga menyediakan pemeriksaan teknis halaman artikel milik sendiri atau situs yang secara jelas memberikan izin.

Aplikasi ini **tidak menjalankan pencarian Google secara otomatis**. Pengguna memulai setiap pencarian dan berpindah halaman hasil secara manual. Program hanya mengamati serta mengolah tangkapan layar yang dihasilkan dari sesi tersebut.

## Alur kerja utama

1. Pengguna menyiapkan daftar artikel dalam berkas CSV.
2. Program memeriksa format CSV, membuat basis data, lalu membuat satu sesi pemeriksaan (*run*) yang menyimpan salinan data artikel dan pengaturan pencarian.
3. Program menyiapkan tiga jenis kueri untuk setiap artikel: judul persis, pemeriksaan URL, dan kata kunci utama.
4. Program membuka Chromium dalam mode Tamu menggunakan profil sementara yang terpisah.
5. Untuk setiap kueri, program menampilkan teks kueri. Pengguna mengetikkannya sendiri pada bilah alamat Google, lalu menekan Enter.
6. Program memeriksa alamat halaman untuk memastikan kueri yang dibuka sesuai. Program tidak membaca struktur halaman, DOM, atau HTML hasil pencarian.
7. Setelah halaman hasil tampil, program mengambil tangkapan layar. Jika target belum ditemukan dan pemeriksaan masih perlu dilanjutkan, pengguna berpindah ke halaman hasil berikutnya secara manual. Program mengambil tangkapan layar halaman tersebut setelah pengguna memberi tanda untuk melanjutkan.
8. Tesseract membaca teks dari tangkapan layar. Qwen3-VL 4B melalui Ollama lokal membantu mengenali hasil organik, iklan, dan bagian lain pada halaman.
9. Logika Python memeriksa hasil pembacaan teks, memvalidasi kecocokan URL, menentukan urutan hasil organik berdasarkan bukti yang memadai, lalu menyimpan pengamatan dan bukti.
10. Setelah sesi selesai atau dihentikan, Chromium ditutup dan profil sementara dibersihkan.
11. Pemeriksaan teknis halaman (*Page QA*) dijalankan pada URL artikel yang telah disediakan. Hasil pemeriksaan, riwayat percobaan, dan laporan disimpan secara lokal.

## Batas penggunaan dan kepatuhan

- Tidak menggunakan Google Search API, Google Search Console API, layanan API hasil pencarian, atau layanan pengambilan peringkat pihak ketiga.
- Tidak membuat atau mengirim kueri Google secara otomatis.
- Tidak mengklik halaman berikutnya secara otomatis. Perpindahan halaman dilakukan oleh pengguna.
- Tidak membaca DOM atau HTML halaman hasil pencarian Google. Pengamatan hasil pencarian berdasarkan tangkapan layar.
- Tidak melewati CAPTCHA, pembatasan akses, atau mekanisme perlindungan Google.
- Jika CAPTCHA atau penolakan akses terdeteksi, pengamatan diberi status `BLOCKED` dan proses dihentikan. Sesi yang sudah memiliki pengamatan `BLOCKED` tidak dapat dilanjutkan; buat sesi baru setelah akses pulih.
- Pemeriksaan Page QA hanya boleh dilakukan pada situs milik sendiri atau situs yang secara jelas memberi izin.

Mode Tamu dan profil sementara membantu memisahkan data peramban lokal, tetapi tidak menghapus catatan di sisi Google dan tidak menjamin hasil pencarian yang netral. Alamat IP, lokasi jaringan, bahasa, pusat data, waktu, dan personalisasi dapat memengaruhi hasil.

## Cara menentukan hasil

Model visual tidak boleh mengarang angka peringkat. Penentuan urutan hasil organik dilakukan oleh logika Python berdasarkan daftar hasil yang klasifikasinya cukup meyakinkan dan didukung teks dari tangkapan layar. Jika bukti visual, pembacaan teks, atau kecocokan URL tidak memadai, hasil dinyatakan belum dapat disimpulkan.

- `FOUND`: URL sasaran terlihat dan cocok dengan bukti tangkapan layar serta pembacaan teks.
- `NOT_FOUND_IN_SCOPE`: URL sasaran tidak terlihat pada halaman yang benar-benar diperiksa. Status ini bukan bukti bahwa artikel tidak terindeks.
- `INCONCLUSIVE`: bukti pembacaan teks, pengenalan visual, atau kecocokan URL belum cukup meyakinkan.
- `BLOCKED`: CAPTCHA atau pembatasan akses terdeteksi; proses pengamatan dihentikan.
- `URL_DIAGNOSTIC`: pemeriksaan kemunculan URL untuk diagnosis, bukan pengukuran peringkat kata kunci.
- Hasil Page QA `PASS` dan `FAIL` menunjukkan pemeriksaan teknis halaman, bukan bukti bahwa halaman sudah atau belum terindeks.

Nilai keyakinan (*confidence*) bukan jaminan kebenaran. Tangkapan layar disimpan agar hasil dapat ditinjau kembali secara manual.

## Teknologi dan kebutuhan

- Python 3.12 atau lebih baru.
- SQLite untuk penyimpanan lokal.
- Playwright dan Chromium untuk pengelolaan peramban serta tangkapan layar.
- Tesseract OCR dengan bahasa Inggris dan Indonesia.
- Ollama lokal dengan model `qwen3-vl:4b`.
- pytest dan Ruff untuk pengujian serta pemeriksaan mutu kode.

Model dijalankan melalui alamat lokal `http://127.0.0.1:11434`. Aplikasi tidak membutuhkan model penyemat (*embedding*) atau model pemrograman tambahan.

## Pemasangan pada Arch Linux

Pasang paket sistem:

~~~bash
sudo pacman -S --needed python python-pip tesseract tesseract-data-eng tesseract-data-ind
~~~

Buat lingkungan Python dan pasang aplikasi:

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

Periksa kebutuhan aplikasi:

~~~bash
tesseract --list-langs
ollama list
seo-test --version
~~~

Daftar bahasa Tesseract harus memuat `eng` dan `ind`.

## Menyiapkan data artikel dan sesi pemeriksaan

Buat berkas CSV berformat UTF-8 dengan kolom wajib:

- `id`: pengenal unik artikel.
- `title`: judul artikel.
- `url`: alamat lengkap artikel.
- `keyword`: satu kata kunci utama untuk artikel tersebut.

Contoh perintah untuk memeriksa CSV, menyiapkan basis data, dan membuat sesi pemeriksaan:

~~~bash
seo-test validate --input data/articles.example.csv
seo-test init-db --db data/seo_testing.db
seo-test create-run --input data/articles.example.csv --db data/seo_testing.db
~~~

Simpan ID sesi pemeriksaan yang ditampilkan. Sesi menyimpan salinan data artikel dan pengaturan pencarian sehingga data yang digunakan tetap konsisten selama pemeriksaan.

Jumlah halaman hasil maksimum ditentukan ketika sesi dibuat melalui pilihan `--pages` dengan rentang 1–10 dan nilai bawaan 10.

## Menjalankan pengamatan Google Penelusuran

Jalankan:

~~~bash
seo-test search-run --db data/seo_testing.db --run-id RUN_ID
~~~

Chromium dalam mode Tamu akan terbuka. Program menampilkan kueri yang harus diperiksa. Ketik kueri tersebut sendiri pada bilah alamat, lalu tekan Enter. Program memastikan alamat halaman sesuai sebelum mengambil tangkapan layar.

Jika target belum ditemukan, pindah ke halaman hasil berikutnya secara manual. Setelah halaman berikutnya tampil, ikuti petunjuk pada terminal untuk melanjutkan pengamatan. Tekan `q` pada permintaan terminal untuk menjeda proses.

Pilihan tambahan:

~~~bash
seo-test search-run --db data/seo_testing.db --run-id RUN_ID \
  --browser-timeout-seconds 600 \
  --model qwen3-vl:4b \
  --ollama-url http://127.0.0.1:11434 \
  --evidence-dir data/evidence
~~~

Halaman yang benar-benar diamati akan disimpan. Kueri yang sudah memiliki hasil tersimpan akan dilewati ketika sesi dilanjutkan. Jika pembacaan teks atau Ollama gagal, program tidak membuat peringkat pengganti; hasil pengamatan sebelumnya tetap tersimpan.

Jika proses dijeda atau mengalami gangguan yang masih dapat dilanjutkan, jalankan kembali perintah dengan ID sesi yang sama. Namun, sesi yang sudah mencatat `BLOCKED` tidak dapat diteruskan. Buat sesi baru setelah pembatasan akses tidak lagi muncul.

## Pemeriksaan teknis halaman

Page QA membuka alamat artikel yang disediakan untuk memeriksa kondisi teknis dan keberadaan konten. Gunakan hanya untuk situs milik sendiri atau situs yang telah memberikan izin.

Jalankan pemeriksaan Page QA saja:

~~~bash
seo-test page-qa --db data/seo_testing.db --run-id RUN_ID
~~~

Atau jalankan alur terpadu:

~~~bash
seo-test workflow --db data/seo_testing.db --run-id RUN_ID
~~~

Alur terpadu melanjutkan pengamatan kueri yang belum selesai, menjalankan Page QA setelah pengamatan kueri selesai, lalu membuat laporan.

Jika Page QA mengalami `PAGE_ERROR`, misalnya karena gangguan peramban atau jaringan, sesi tetap berstatus berjalan dan dapat dilanjutkan. Saat alur dijalankan kembali, artikel dengan percobaan terakhir `PAGE_ERROR` akan diperiksa ulang. Riwayat percobaan sebelumnya tetap disimpan.

Hasil `PASS`, `FAIL`, dan `INCONCLUSIVE` merupakan hasil pemeriksaan, bukan kegagalan pelaksanaan yang otomatis diulang. Ringkasan laporan menggunakan hasil Page QA terbaru untuk setiap artikel, sedangkan seluruh riwayat percobaan tetap tersedia pada bagian rincian.

Pilihan `--headed` dan `--timeout-ms` tersedia untuk Page QA. Pilihan `--model`, `--ollama-url`, `--browser-timeout-seconds`, dan `--evidence-dir` tersedia untuk pengamatan SERP.

## Melihat laporan dan bukti

Buat atau tampilkan laporan sesi:

~~~bash
seo-test report --db data/seo_testing.db --run-id RUN_ID
~~~

Laporan teks disimpan pada direktori `reports/`. Basis data, tangkapan layar, teks hasil pembacaan, dan laporan disimpan secara lokal. Jangan masukkan data hasil pemeriksaan tersebut ke Git.

Basis data menyimpan informasi sesi, salinan artikel, status pengamatan, waktu pemeriksaan, nilai keyakinan, teks hasil pembacaan, analisis model visual, dan lokasi berkas bukti.

## Menjalankan pengujian pengembang

Jalankan pengujian dan pemeriksaan mutu kode:

~~~bash
pytest
ruff check .
~~~

Pengujian otomatis menggunakan data contoh, tiruan layanan, dan pengujian peramban lokal. Alur integrasi berkelanjutan tidak menjalankan pencarian Google sungguhan dan tidak membutuhkan server Ollama. Pengujian langsung pada Google tetap dilakukan secara manual oleh pengguna setelah aplikasi siap.

## Status pengembangan

Implementasi saat ini mencakup pengelolaan data artikel, basis data, pengamatan SERP berbasis tangkapan layar, pembacaan teks, analisis visual lokal, pemeriksaan Page QA, alur yang dapat dilanjutkan, penyimpanan bukti, dan laporan. Penyelesaian implementasi tetap menjadi prioritas sebelum uji penerimaan langsung.

Uji penerimaan langsung merupakan tahap terpisah: pengguna sendiri membuka Google, mengetik kueri yang ditampilkan, dan berpindah halaman hasil secara manual. Program tidak mengotomatisasi pengiriman kueri Google.
