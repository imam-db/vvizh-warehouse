# 0003. Situs statis dari generator Python, hasilnya di-commit, di-host di Cloudflare Workers

- Status: Diterima
- Tanggal: 2026-12-18

## Konteks

Situs wadah menyajikan beberapa halaman kasus dengan templat yang sama ([ADR 0001](0001-satu-situs-wadah-banyak-kasus.md)), dari data JSON yang disalin dari repo kasus ([ADR 0002](0002-kontrak-data-ekspor-kasus.md)). Isinya hampir seluruhnya statis: teks, tabel, dan grafik yang hanya berubah ketika data kasus diperbarui.

Situs vvizh lain di-host sebagai Cloudflare Workers static assets yang di-deploy oleh Workers Builds dari GitHub ([ADR 0006 vvizh](https://github.com/imam-db/vvizh/blob/main/docs/adr/0006-konfigurasi-deploy-workers-di-repo.md)). Situs `listening.vvizh.com` memakai HTML, CSS, dan JavaScript biasa tanpa build ([ADR 0006 spotify-elt](https://github.com/imam-db/spotify-elt/blob/main/docs/adr/0006-static-dashboard-on-cloudflare.md)). Pemilik bekerja terutama dengan Python dan SQL.

## Keputusan

- **Generator Python.** `scripts/build.py` (Python 3.12 dengan uv, Jinja2) membaca `cases/<slug>/` dan menulis HTML statis ke `site/`. Grafik digambar sebagai **SVG inline saat build**, jadi halaman tidak butuh JavaScript untuk menampilkan isinya. JavaScript hanya boleh dipakai untuk interaksi tambahan, seperti tooltip.
- **Hasil build di-commit.** `site/` masuk git, seperti JSON dashboard di repo Spotify. Cloudflare men-deploy `site/` apa adanya, tanpa langkah build. CI menjalankan generator lalu gagal bila hasilnya berbeda dengan `site/` yang di-commit, sehingga `site/` tidak pernah tertinggal dari sumbernya.
- **Hosting.** Cloudflare Workers static assets (`wrangler.jsonc`, `assets.directory: ./site`), di-deploy oleh Workers Builds dari `imam-db/vvizh-warehouse`, dengan custom domain `warehouse.vvizh.com`. Watch path `site/**` dan `wrangler.jsonc`, sehingga perubahan dokumen saja tidak memicu deploy.
- **Desain mengikuti vvizh.com.** Situs memakai token desain vvizh: latar `#060D0A`, aksen `#39FF8F`, teks `#E8E8E8` dan `#8A8A8A`, serta font DM Serif Display, DM Sans, dan DM Mono. Pengunjung yang datang dari kartu portfolio merasa masih di rumah yang sama.
- **Bahasa.** Isi situs berbahasa Inggris, sama dengan vvizh.com dan pembacanya, dengan format angka Inggris. Dokumen repo (ADR, spesifikasi, CHANGELOG) berbahasa Indonesia, mengikuti aturan dokumentasi pemilik.

## Pilihan lain yang ditimbang

- **HTML tulis tangan tanpa build (seperti listening.vvizh.com):** paling sederhana untuk satu halaman, tapi templat yang sama untuk banyak kasus akan disalin-tempel, dan grafik harus digambar oleh JavaScript di browser.
- **Generator dijalankan oleh Workers Builds (tanpa commit hasil):** `site/` tidak perlu masuk git, tapi build Cloudflare harus memasang uv dan dependensi Python. Kegagalan baru ketahuan saat deploy, dan hasilnya tidak bisa ditinjau di diff PR.
- **Framework situs statis (Astro, Evidence.dev, Observable Framework):** kuat untuk halaman data, tapi menambah toolchain Node di repo yang selebihnya Python, untuk kebutuhan yang dapat dipenuhi Jinja2 dan SVG.
- **React seperti vvizh.com:** menyamakan teknologi dengan portfolio, tapi butuh bundle JavaScript untuk konten yang statis.
- **Deploy dari GitHub Actions dengan `wrangler deploy`:** perlu token Cloudflare sebagai secret GitHub. Workers Builds menarik langsung dari repo, sama seperti situs vvizh lain.

## Akibat

- Halaman cepat dan tetap terbaca tanpa JavaScript, dan grafik ikut terindeks mesin pencari sebagai teks SVG.
- Setiap perubahan templat atau data menghasilkan diff `site/` yang ikut ditinjau di PR. Diff itu bisa besar, tapi selalu menunjukkan apa yang akan tampil.
- Kontributor harus menjalankan `scripts/build.py` sebelum commit. CI menolak commit yang lupa melakukannya.
- Menghubungkan repo di dashboard Cloudflare dan memasang custom domain adalah langkah manual satu kali oleh pemilik.
- Grafik terbatas pada jenis yang digambar sendiri oleh generator (batang, garis, heatmap, tabel). Jenis grafik baru berarti kode baru di generator beserta tesnya.
