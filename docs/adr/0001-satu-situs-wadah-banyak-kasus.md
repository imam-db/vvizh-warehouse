# 0001. warehouse.vvizh.com sebagai satu situs wadah banyak kasus, satu repo per kasus

- Status: Diterima
- Tanggal: 2026-12-18

## Konteks

Kasus pemodelan data pertama, [Pharmacy Warehouse](https://github.com/imam-db/pharmacy-warehouse), hanya punya repo GitHub dan dbt docs bawaan di GitHub Pages. Di portfolio vvizh.com, kartunya menautkan langsung ke GitHub ([ADR 0012 vvizh](https://github.com/imam-db/vvizh/blob/main/docs/adr/0012-work-boleh-berisi-repo-publik.md)). Pengunjung yang bukan data engineer tidak melihat apa hasil dari pemodelan itu: temuannya hanya ada sebagai tabel markdown di dalam repo.

Kasus serupa akan bertambah, misalnya warehouse untuk domain lain. Kalau setiap kasus membuat situs sendiri, tampilan, cara deploy, dan kualitasnya akan berbeda-beda, dan setiap kasus butuh subdomain baru.

## Keputusan

- **Satu situs, banyak kasus.** `warehouse.vvizh.com` menjadi wadah untuk semua kasus pemodelan data / data warehouse. Beranda (`/`) mendaftar kasus, setiap kasus punya halaman di `/<slug>/`. Kasus pertama adalah `/pharmacy/`.
- **URL kasus bersifat permanen.** Slug tidak diganti setelah terbit, karena kartu di vvizh.com dan tautan luar menunjuk ke sana.
- **Satu repo per kasus, situs di repo sendiri.** Setiap kasus tetap punya repo sendiri dengan kode, CI, tes, dbt docs, dan temuannya. Situs wadah tinggal di repo terpisah, `imam-db/vvizh-warehouse`, dan hanya menyajikan keluaran kasus. Logika data tidak ditulis ulang di repo situs.
- **Kartu di vvizh.com tetap satu per kasus,** menautkan ke halaman kasusnya (`/pharmacy/`), bukan ke beranda wadah. Setiap kasus bisa berstatus "Live" sendiri-sendiri.
- **Cakupan nama "warehouse":** kasus yang intinya pemodelan data dan data warehouse (OLTP ke star schema, SCD, fakta dan dimensi, kualitas data). Proyek data jenis lain, seperti pipeline ingest atau dashboard, tetap menjadi kartu sendiri di vvizh.com dengan situsnya masing-masing.

## Pilihan lain yang ditimbang

- **Situs per kasus** (`pharmacy.vvizh.com`, dst.): sederhana untuk kasus pertama, tapi setiap kasus baru mengulang kerangka, desain, dan deploy, dan subdomain bertambah terus.
- **Halaman di dalam vvizh.com** (`vvizh.com/work/pharmacy`): portfolio itu situs satu halaman berbasis React. Menambahkan halaman detail dengan grafik dan tabel per kasus mengubah arsitekturnya, dan setiap kasus ikut membesarkan bundle portfolio.
- **Situs di dalam repo kasus** (folder `site/` di `pharmacy-warehouse`, seperti `listening.vvizh.com` di repo Spotify): cocok untuk satu kasus, tapi wadah untuk banyak kasus tidak bisa dimiliki oleh salah satunya.
- **Subdomain `data.vvizh.com`:** lebih umum, tapi akan menampung jenis proyek yang sudah punya tempat sendiri di vvizh.com. "Warehouse" menjelaskan isinya dengan tepat.
- **Hanya dbt docs di subdomain sendiri:** murah, tapi dbt docs adalah dokumentasi teknis (lineage, kolom). Tampilan itu tidak menceritakan kasus dan temuannya.

## Akibat

- Kasus baru cukup menyediakan keluaran sesuai kontrak data ([ADR 0002](0002-kontrak-data-ekspor-kasus.md)) dan teks halamannya. Kerangka, desain, dan deploy sudah tersedia.
- Ada dua repo yang harus selaras: repo kasus mengekspor, repo situs menyajikan. Kontrak data yang berversi menjadi batas di antara keduanya.
- Kartu Pharmacy Warehouse di vvizh.com akan berubah dari jenis `repo` menjadi situs "Live" setelah halaman `/pharmacy/` terbit. Perubahan itu dikerjakan di repo vvizh mengikuti aturannya sendiri, termasuk ADR 0003 vvizh (hanya klaim berbukti).
- Mengganti subdomain atau slug kelak berarti menyiapkan pengalihan permanen dari alamat lama.
