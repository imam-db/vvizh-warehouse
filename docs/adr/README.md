# Architecture Decision Records

Catatan **kenapa** keputusan besar diambil. ADR yang sudah diterima tidak diubah isinya; bila keputusan berubah, tulis ADR baru dan tandai yang lama "Digantikan oleh NNNN". Templat: [templat.md](templat.md).

| No. | Judul | Status | Tanggal |
| --- | --- | --- | --- |
| [0001](0001-satu-situs-wadah-banyak-kasus.md) | warehouse.vvizh.com sebagai satu situs wadah banyak kasus, satu repo per kasus | Diterima | 2026-12-18 |
| [0002](0002-kontrak-data-ekspor-kasus.md) | Kontrak data: repo kasus mengekspor JSON berversi, situs menyalinnya ke repo | Diterima | 2026-12-18 |
| [0003](0003-situs-statis-dari-generator-python.md) | Situs statis dari generator Python, hasilnya di-commit, di-host di Cloudflare Workers | Diterima | 2026-12-18 |
