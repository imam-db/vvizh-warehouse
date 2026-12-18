# Spesifikasi: warehouse.vvizh.com

Status: **Draf** · Dibuat: 2026-12-18 · ADR terkait: [0001](../adr/0001-satu-situs-wadah-banyak-kasus.md), [0002](../adr/0002-kontrak-data-ekspor-kasus.md), [0003](../adr/0003-situs-statis-dari-generator-python.md)

## 1. Tujuan

Satu situs yang menyajikan kasus-kasus pemodelan data dan data warehouse milik vvizh, dimulai dari Pharmacy Warehouse. Setiap kasus mendapat halaman yang menjelaskan masalahnya, bagaimana datanya dimodelkan, apa yang ditemukan, dan bagaimana kebenarannya diuji. Semuanya diambil dari repo kasus, bukan ditulis ulang.

Pengunjung dan apa yang mereka dapat:

| Pengunjung | Waktu | Yang harus mereka bawa pulang |
| --- | --- | --- |
| Perekrut atau calon klien, datang dari vvizh.com | ±2 menit | Kasusnya apa, apa yang dibangun, temuan bisnis yang konkret, dan bahwa semuanya bisa dicek |
| Data engineer atau analis | 10 menit atau lebih | Grain setiap fakta, cara SCD2 dan data telat ditangani, SQL di balik setiap temuan, tes rekonsiliasi, lalu masuk ke repo dan dbt docs |

Bukan tujuan: dashboard BI interaktif, data real-time, atau tempat untuk proyek data jenis lain ([ADR 0001](../adr/0001-satu-situs-wadah-banyak-kasus.md)).

## 2. Cakupan

**Versi 1:**

- Beranda (`/`) dengan daftar kasus.
- Halaman kasus Pharmacy (`/pharmacy/`) lengkap: kasus, arsitektur, star schema, 10 temuan dengan grafik, pengujian, dan tautan.
- Halaman 404.
- Kontrak data versi 1 dan perintah ekspornya di repo `pharmacy-warehouse`.
- Deploy ke `warehouse.vvizh.com`.
- Kartu Pharmacy Warehouse di vvizh.com berubah menjadi situs "Live" yang menautkan ke `/pharmacy/`.

**Di luar cakupan versi 1** (kandidat pengembangan lanjutan):

- Query star schema langsung di browser (DuckDB-WASM atas subset Parquet kecil).
- dbt docs di bawah domain yang sama (`/pharmacy/docs/`). Untuk sementara tetap di GitHub Pages dan ditautkan.
- Kasus kedua.
- Versi bahasa Indonesia.

## 3. Struktur URL

| URL | Isi |
| --- | --- |
| `/` | Beranda: pengantar singkat dan kartu per kasus |
| `/<slug>/` | Halaman kasus. Slug permanen ([ADR 0001](../adr/0001-satu-situs-wadah-banyak-kasus.md)) |
| `/<slug>/#<bagian>` | Anchor per bagian dan per temuan (mis. `#finding-02`), supaya bisa ditautkan langsung |
| `/assets/` | CSS, font lokal bila ada, gambar bersama |
| `/404.html` | Halaman tidak ditemukan |

## 4. Arsitektur dan alur data

```mermaid
flowchart LR
  subgraph kasus["repo kasus (mis. pharmacy-warehouse)"]
    A["analysis/*.sql + marts"] --> E["perintah ekspor"]
    E --> X["export/case.json\nexport/results/*.json\nexport/assets/*.svg"]
  end
  subgraph situs["repo vvizh-warehouse"]
    S["scripts/sync_case.py"] --> C["cases/&lt;slug&gt;/data/ + SOURCE"]
    T["cases/&lt;slug&gt;/page.md\n(teks Inggris)"] --> B
    C --> B["scripts/build.py\n(Jinja2 + SVG)"]
    B --> O["site/ (di-commit)"]
  end
  X --> S
  O --> W["Cloudflare Workers Builds\nwarehouse.vvizh.com"]
```

1. Repo kasus menjalankan perintah ekspornya dan meng-commit `export/` ([ADR 0002](../adr/0002-kontrak-data-ekspor-kasus.md)).
2. Di repo situs, `uv run python scripts/sync_case.py pharmacy --from ../pharmacy-warehouse` menyalin `export/` ke `cases/pharmacy/data/`. Skrip menolak bila repo kasus punya perubahan yang belum di-commit, lalu mencatat commit sumbernya di `SOURCE`.
3. `uv run python scripts/build.py` memvalidasi data, merender halaman, dan menulis `site/`.
4. Commit dan push. Workers Builds men-deploy `site/` ([ADR 0003](../adr/0003-situs-statis-dari-generator-python.md)).

### 4.1 Deploy (fase 4)

- `wrangler.jsonc` menyajikan `./site` sebagai aset statis, dengan `not_found_handling: "404-page"` dan `html_handling: "auto-trailing-slash"` (`/pharmacy` dialihkan ke `/pharmacy/`). Tidak ada perintah build di Cloudflare: `site/` sudah di-commit dan dicek CI.
- `scripts/build.py` juga menulis `site/_headers` (header keamanan dan cache untuk aset), `site/sitemap.xml` tanpa `lastmod` supaya tetap deterministik, dan `site/robots.txt`.
- Gambar pratinjau tautan (`og:image`, 1200×630 PNG) dibuat `scripts/og_image.py` dari `templates/og.html` dengan Chrome atau Edge headless, lalu di-commit di `static/og/`. Tidak dijalankan di CI karena butuh browser. Tag `og:image` hanya muncul bila gambarnya ada.
- CI (`.github/workflows/ci.yml`): `ruff`, `pytest`, build, lalu gagal bila `site/` berbeda dari yang di-commit.

Langkah Cloudflare, dikerjakan pemilik setelah repo ada di GitHub:

1. Dashboard Cloudflare → Workers & Pages → Create → Import a repository → `imam-db/vvizh-warehouse`, branch produksi `main`.
2. Build command dikosongkan. Deploy command bawaan (`npx wrangler deploy`) membaca `wrangler.jsonc`.
3. Worker `vvizh-warehouse` → Settings → Domains & Routes → Add → Custom domain `warehouse.vvizh.com`. Zona `vvizh.com` sudah di Cloudflare, jadi DNS dan sertifikat dibuat otomatis.
4. Cek: `https://warehouse.vvizh.com/`, `/pharmacy/`, `/pharmacy` (dialihkan), halaman yang tidak ada (404), dan pratinjau tautan.

Sebelum terbit, commit sumber data Pharmacy (`cases/pharmacy/data/SOURCE`) harus ada di GitHub. Bila belum, tautan "SQL on GitHub" mengarah ke 404.

Struktur repo situs:

```
cases/<slug>/
  page.md          # teks halaman (Inggris) dengan rujukan nilai, lihat §6
  charts.toml      # grafik per temuan: tabel sumber, kolom, jenis grafik
  data/            # salinan export/ dari repo kasus (jangan diedit tangan)
    SOURCE         # repo, commit, tanggal sinkronisasi
schemas/case-v1.schema.json, results-v1.schema.json
templates/         # Jinja2: base, home, case, potongan per bagian
scripts/build.py, sync_case.py, og_image.py
static/            # CSS, favicon, og/<nama>.png
.github/workflows/ci.yml
src/warehouse_site/  # modul generator: muat data, format angka, grafik SVG
site/              # hasil build, di-commit
tests/
wrangler.jsonc
```

## 5. Kontrak data versi 1

Ditulis repo kasus ke `export/`. Semua file UTF-8 dengan kunci terurut dan tanpa waktu jam dinding.

**`case.json`**

```json
{
  "schema_version": "1.0",
  "slug": "pharmacy",
  "title": "Pharmacy Warehouse",
  "repo_url": "https://github.com/imam-db/pharmacy-warehouse",
  "docs_url": "https://imam-db.github.io/pharmacy-warehouse/",
  "data": { "seed": 42, "period_start": "2025-01-01", "period_end": "2025-12-31", "stores": 8, "branches": 9 },
  "stack": ["Postgres", "Python", "dbt", "DuckDB", "GitHub Actions"],
  "dbt": { "models": 37, "tests": 189, "seeds": 1 },
  "tables": [
    { "name": "fct_sales_line", "kind": "fact", "fact_type": "transaction",
      "grain": "One line item on one till transaction", "rows": 335466 },
    { "name": "dim_product", "kind": "dimension", "scd": 2,
      "summary": "Products, versioned when name, category, drug class, prescription rule or price changes", "rows": 221 }
  ],
  "analyses": ["01", "02", "03", "04", "05", "06", "07", "08", "09", "10"],
  "assets": ["architecture.svg"]
}
```

**`results/<id>.json`**, satu per analisis (`id` = nomor dua digit, mis. `02`):

```json
{
  "schema_version": "1.0",
  "id": "02",
  "slug": "kerugian_kedaluwarsa",
  "sql_path": "analysis/02_kerugian_kedaluwarsa.sql",
  "tables": [
    {
      "title": "<judul query dari komentar pertama SQL>",
      "columns": [{ "name": "supplier", "type": "VARCHAR" }, { "name": "kerugian_juta", "type": "DOUBLE" }],
      "rows": [["PBF-04", 2.39]]
    }
  ]
}
```

- `fact_type`: `transaction`, `periodic_snapshot`, atau `accumulating_snapshot`. `scd` hanya ada pada dimensi yang berversi (1 atau 2).
- `kind`, `fact_type`, `grain`, `scd`, dan `summary` berasal dari `config.meta` model dbt di repo kasus, sehingga sumbernya satu dan ikut tampil di dbt docs. Teksnya sudah berbahasa Inggris.
- `case.json` tidak memuat commit sumber, supaya isinya tidak berubah di setiap commit repo kasus. Commit sumber dicatat situs di `cases/<slug>/data/SOURCE`.

Aturan:

- Nilai disimpan mentah: angka sebagai angka, tanggal sebagai string ISO, null sebagai `null`. Tidak ada pemisah ribuan atau satuan di dalam nilai.
- Nama kolom mengikuti SQL repo kasus apa adanya, walaupun berbahasa Indonesia. Label tampilan ditentukan di `charts.toml`.
- Urutan tabel di dalam satu file sama dengan urutan query di file SQL-nya.
- `sql_path` boleh menunjuk ke folder bila analisisnya terdiri dari beberapa file (mis. `analysis/10_oltp_vs_star/`).
- Angka desimal dibulatkan ke 6 angka di belakang koma, cukup untuk tampilan dan menghapus derau penjumlahan paralel.
- Pengecualian determinisme: waktu eksekusi query (analisis 10) adalah hasil ukur dan berubah di setiap run.
- `assets/` hanya berisi gambar yang dibuat repo kasus sendiri (mis. diagram arsitektur).
- Perubahan yang tidak kompatibel (mengganti nama atau menghapus kunci) menaikkan versi ke `2.0`, dan situs menambahkan skema baru alih-alih mengubah yang lama.

## 6. Teks halaman dan rujukan nilai

`cases/<slug>/page.md` adalah markdown dengan blok Jinja2. Teks ditulis dalam bahasa Inggris. Setiap angka yang berasal dari data dirujuk, tidak diketik:

```
Batches that arrive with little shelf life left expire
{{ value("02", table=2, where={"umur_pendek_saat_diterima": True}, col="peluang_kedaluwarsa_pct") | pct }}
of the time, against
{{ value("02", table=2, where={"umur_pendek_saat_diterima": False}, col="peluang_kedaluwarsa_pct") | pct }}
for normal ones.
```

- `value()` gagal bila filternya tidak menemukan tepat satu baris, bila kolomnya tidak ada, atau bila nilainya null.
- Rujukan lain (fase 2–3): `total()`, `lowest()`, `highest()` dan `column()` atas satu kolom angka (dengan `where` opsional), `rows(nama_tabel)` dan `count(kind)` dari `case.json`, serta `case.*`.
- `finding(id)` menyisipkan grafik temuan itu, tabel hasil lengkap di `<details>`, dan tautan SQL.
- Filter format: `int` (`335,466`), `pct` (`25.8%`), `idr` (`Rp 7.92 billion`, `Rp 2.4 million`), `ms`, `date`. Format Inggris di semua tempat.
- Perbandingan turunan seperti "32 times" dihitung di templat dari dua nilai (`ratio()`), tidak diketik.
- Kalimat yang menafsirkan data tetap harus jujur tentang batas data sintetis, sama seperti `analysis/README.md` di repo kasus.

## 7. Halaman

### 7.1 Beranda `/`

- Judul situs dan satu paragraf: apa wadah ini (kasus pemodelan data, masing-masing dengan repo publik dan data yang dapat dibangun ulang).
- Kartu per kasus: judul, satu kalimat, tiga statistik dari `case.json`, stack, dan tautan ke halaman kasus.
- Tautan kembali ke vvizh.com.
- Bila hanya ada satu kasus, beranda tetap ada dan tidak mengalihkan ke kasus itu, supaya URL beranda stabil saat kasus bertambah.

### 7.2 Halaman kasus `/<slug>/`

Urutan bagian (anchor dalam kurung):

1. **Pembuka** (`#top`): judul, satu paragraf kasus, 4 statistik (mis. baris penjualan, jumlah fakta dan dimensi, jumlah tes dbt, periode data), tombol ke repo dan dbt docs.
2. **The case** (`#case`): tabel "yang terjadi di apotek → tantangan data engineering-nya", seperti di README repo kasus.
3. **Architecture** (`#architecture`): diagram dari `assets/architecture.svg`, ditampilkan sebagai gambar yang bisa diperbesar (tautan ke file aslinya).
4. **Star schema** (`#model`): tabel fakta dan dimensi dari `case.json`, dengan jenis fakta, grain, SCD, dan jumlah baris.
5. **Findings** (`#findings`, lalu `#finding-01` sampai `#finding-10`): satu blok per analisis berisi pertanyaan, jawaban satu-dua kalimat dengan angka dari rujukan nilai, satu grafik, tabel data lengkap di dalam `<details>`, dan tautan "SQL on GitHub" ke `sql_path` pada commit sumber.
6. **How it is tested** (`#tests`): rekonsiliasi ledger vs snapshot, incremental = full refresh, build reprodusibel, CI. Jumlah tes dari `case.json`.
7. **Run it yourself** (`#run`): tiga perintah dari README repo kasus dan tautan ke repo.
8. **Footer:** commit sumber data (`SOURCE`), tanggal sinkronisasi, tautan ke vvizh.com.

Grafik ditentukan di `cases/<slug>/charts.toml`: tabel sumber, kolom label dan nilai, jenis (`bars`, `paired_bars`, `dumbbell`, `heatmap`, `lines`), format, dan terjemahan label data ke bahasa Inggris (`[labels]`). Grafik yang tidak dipanggil lewat `finding()` di `page.md` menggagalkan build.

Rancangan awal grafik Pharmacy (fase 0):

| # | Temuan | Grafik |
| --- | --- | --- |
| 01 | Stok mendekati kedaluwarsa per cabang | Batang horizontal |
| 02 | Kerugian kedaluwarsa per supplier; umur pendek vs normal | Dua batang berdampingan + batang per supplier |
| 03 | Kinerja supplier | Batang (tepat waktu %) |
| 04 | Margin sebelum/sesudah kenaikan harga | Dumbbell (dua titik per produk) |
| 05 | Retensi kohort member | Heatmap kohort × bulan |
| 06 | Segmentasi RFM | Batang ganda: porsi member vs porsi pendapatan |
| 07 | Rekomendasi transfer stok | Tabel saja |
| 08 | Resep vs non-resep, jam sibuk | Heatmap jam × hari |
| 09 | Dampak kasir offline | Garis revisi harian |
| 10 | OLTP vs star schema | Batang selisih per kategori + dua angka waktu query |

Yang ditetapkan di fase 3, setelah melihat bentuk setiap tabel:

| # | Grafik | Beda dari rancangan dan alasannya |
| --- | --- | --- |
| 01 | Batang: porsi stok yang kedaluwarsa dalam 90 hari per cabang | – |
| 02 | Batang umur pendek vs normal, lalu batang ganda per supplier (tiap ukuran berskala sendiri) | Skala terpisah, karena porsi batch umur pendek (±10%) dan rasio kerugian (±0,2%) jauh berbeda besarnya |
| 03 | Batang ganda terlambat vs kurang kirim per supplier, lalu garis keterlambatan per bulan | Menunjukkan bahwa supplier gagal dengan cara berbeda, dan bahwa tidak ada pola musim |
| 04 | Dumbbell per kategori | Per kategori, bukan per produk: hasil query memang per kategori |
| 05 | Heatmap kohort × bulan | – |
| 06 | Batang ganda porsi member vs porsi pendapatan | – |
| 07 | Batang nilai yang diselamatkan per transfer | Grafik, bukan tabel saja: kecilnya nilai adalah pesannya |
| 08 | Garis porsi transaksi per jam, hari kerja vs akhir pekan | Garis, bukan heatmap: ekspor hanya punya dua kelompok hari |
| 09 | Batang porsi transaksi telat per cabang | Bukan garis revisi harian: ekspor hanya memuat ringkasan dan lima hari terburuk |
| 10 | Batang ganda per kategori: star schema vs OLTP | Waktu query ada di tabel markdown, bukan grafik |

## 8. Desain

- Token dari vvizh.com ([ADR 0003](../adr/0003-situs-statis-dari-generator-python.md)): latar `#060D0A`, aksen `#39FF8F` (dipakai hemat: tautan, satu seri yang disorot), teks `#E8E8E8`, teks redup `#8A8A8A`. Font DM Serif Display (judul), DM Sans (isi), DM Mono (angka, label grafik, kode).
- Lebar baca maksimal ±70 karakter untuk teks. Grafik dan tabel boleh lebih lebar.
- Grafik: satu pesan per grafik, judul berupa kalimat temuan (bukan nama tabel), label langsung pada data alih-alih legenda bila memungkinkan, warna seri dari palet terbatas yang lolos kontras di latar gelap. Setiap SVG punya `<title>` dan `<desc>`, dan datanya juga tersedia sebagai tabel.
- Responsif dari 360 px. Grafik lebar menyesuaikan dengan `viewBox`, dan tabel lebar bisa digulir horizontal di dalam wadahnya.
- Tanpa JavaScript, semua isi tetap terbaca. Tooltip grafik (opsional) adalah satu-satunya JavaScript.
- Meta: `title`, `description`, Open Graph (gambar arsitektur sebagai `og:image`), `canonical`.

## 9. Pengujian

- **Kontrak:** setiap file di `cases/*/data/` lolos skema JSON versinya. Ada tes yang memastikan file yang rusak ditolak dengan pesan yang jelas.
- **Rujukan nilai:** `value()` dengan nol baris, lebih dari satu baris, kolom salah, atau nilai null menggagalkan build. Diuji dengan data contoh kecil.
- **Format angka:** tes unit untuk `int`, `pct`, `idr`, `ms`, `date`, termasuk nilai nol, negatif, dan sangat besar.
- **Grafik:** setiap jenis grafik menghasilkan SVG yang deterministik dan valid sebagai XML, dengan `<title>` dan `<desc>`; panjang batang proporsional; nilai null ditangani; konfigurasi `charts.toml` yang salah ditolak. Tanpa tes snapshot: tes `site/` yang di-commit sudah menangkap perubahan keluaran.
- **Build:** `scripts/build.py` dua kali menghasilkan `site/` yang identik. Semua tautan internal dan anchor di `site/` menunjuk ke target yang ada.
- **CI (GitHub Actions):** `ruff`, `pytest`, build, lalu `git diff --exit-code site/`.

Catatan: di repo `pharmacy-warehouse`, push dan pull request tidak memicu GitHub Actions; hanya `workflow_dispatch` yang jalan (lihat CHANGELOG repo itu). Repo situs perlu dicek sejak push pertama. Bila mengalami hal yang sama, CI dijalankan manual sampai GitHub Support menjawab.

## 10. Langkah kerja

| Fase | Isi | Repo |
| --- | --- | --- |
| 0 | Fondasi dokumen: ADR 0001–0003, spesifikasi ini, roadmap | vvizh-warehouse |
| 1 | Ekspor kontrak v1: `analysis/run.py` menulis JSON mentah di samping markdown, `scripts/export_site.py` menulis `case.json` dan menyalin aset, tes, `export/` di-commit | pharmacy-warehouse |
| 2 | Kerangka generator: muat dan validasi data, `value()`, format angka, templat dasar, beranda, halaman kasus tanpa grafik, sinkronisasi | vvizh-warehouse |
| 3 | Grafik SVG dan 10 temuan Pharmacy dengan teks Inggris | vvizh-warehouse |
| 4 | CI, `wrangler.jsonc`, repo publik, deploy, custom domain (langkah Cloudflare manual oleh pemilik) | vvizh-warehouse |
| 5 | Kartu di vvizh.com: jenis situs, tautan ke `/pharmacy/`, screenshot dari situs live | vvizh |

## 11. Kriteria selesai

- [ ] `warehouse.vvizh.com/` dan `warehouse.vvizh.com/pharmacy/` live dengan HTTPS.
- [x] Setiap angka di halaman Pharmacy berasal dari `cases/pharmacy/data/`, dan build gagal bila rujukan apa pun rusak.
- [x] Semua 10 temuan tampil dengan grafik, tabel data, dan tautan ke SQL-nya pada commit sumber.
- [x] Halaman terbaca utuh tanpa JavaScript dan rapi di lebar 360 px dan desktop.
- [ ] Dua kali build dari sumber yang sama menghasilkan `site/` yang identik, dan CI memastikan `site/` yang di-commit sesuai sumbernya.
- [x] Menambahkan kasus kedua hanya butuh `cases/<slug>/` baru, tanpa mengubah generator (dibuktikan dengan kasus contoh kecil di tes).
- [ ] Kartu Pharmacy Warehouse di vvizh.com menautkan ke `/pharmacy/` sebagai situs live.

## 12. Pertanyaan terbuka

- Teks Inggris setiap temuan disusun dari `analysis/README.md` (bahasa Indonesia) di repo kasus. Draf ditulis di fase 3 dan **menunggu tinjauan pemilik** sebelum terbit di fase 4.
- Apakah dbt docs perlu dipindah ke `/pharmacy/docs/` supaya pengunjung tetap di satu domain? Ditunda sampai versi 1 terbit.
- ~~Font: Google Fonts atau disajikan sendiri?~~ Diputuskan di fase 2: dimuat dari Google Fonts seperti vvizh.com, supaya sama persis dengan portfolio dan tanpa file font di repo. Bisa ditinjau ulang bila privasi atau kecepatan jadi masalah.
- ~~`og:image` belum ada.~~ Diputuskan di fase 4: PNG per halaman dari `scripts/og_image.py`, lihat §4.1.
