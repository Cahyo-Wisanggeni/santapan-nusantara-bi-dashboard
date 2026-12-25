# Dashboard Pemasaran Pelanggan

Dashboard Streamlit tentang belanja dan respons kampanye 2.228 pelanggan PT Santapan Nusantara Retail. Dibuat untuk sertifikasi Data Analyst LSP TIK Global (Skema `TIKGLOBAL/LSP-0017/SKM/2024`, Modul 6).

**Buka aplikasi:** https://cahyowisanggeni-dashboard-santapan-nusantara.streamlit.app/

Kalau yang muncul halaman tidur, klik tombolnya dan tunggu sampai aplikasi menyala.

![Halaman ringkasan: respons kampanye 14,86% di bawah impas 27,27%, enam filter, funnel respons, dan tren per bulan pendaftaran](assets/readme/ringkasan.webp)

## Temuan utama

- Kampanye terakhir merugi. Hanya 14,86% pelanggan merespons, padahal impasnya 27,27%. Selisih bersihnya −3.043 unit.
- VIP Tanpa Anak adalah satu-satunya segmen yang mencapai impas, dengan respons 31,80% dan surplus 260 unit. Segmen ini berisi 23,4% pelanggan, tetapi menyumbang 55,4% belanja.
- Wines dan Meat menyumbang 77,7% dari total belanja.
- Satu transaksi katalog berkaitan dengan tambahan belanja 69,31. Untuk toko fisik angkanya 31,38, dan untuk web 29,42.

Impas dihitung dari biaya 3 per kontak dan hasil 11 per respons, sesuai kolom `Z_CostContact` dan `Z_Revenue`.

## Isi dashboard

### Filter

Dashboard bisa disaring menurut periode pendaftaran, segmen, pendidikan, status anak, usia, dan status pernikahan. Pada gambar ini hanya segmen VIP Tanpa Anak yang dipilih, dan selisih bersih kampanye berubah dari −3.043 menjadi +260. Tombol **Unduh CSV** menyimpan data pelanggan yang lolos filter.

![Filter segmen VIP Tanpa Anak: respons 31,80% mencapai impas, selisih bersih +260](assets/readme/filter-vip.webp)

### Ringkasan Eksekutif 4P

Funnel respons kampanye dan tren per bulan pendaftaran ada di bagian atas tab ini. Di bawahnya ada belanja per kategori produk, respons enam kampanye, dan perbandingan segmen.

![Belanja per kategori produk, respons enam kampanye terhadap impas, serta belanja dan respons per segmen](assets/readme/4p.webp)

### Analisis 4P & Segmentasi

Tab ini membandingkan belanja menurut pendidikan dan status anak, transaksi per kanal, serta pendapatan dan belanja setiap pelanggan. Profil keempat segmen K-Means ada di tabel paling bawah.

![Median belanja menurut pendidikan dan status anak, transaksi per kanal dan segmen, serta sebaran pendapatan dan belanja](assets/readme/analisis.webp)

### Korelasi, Confounder & Audit Data

Tab ini memeriksa apakah sebuah hubungan tetap ada setelah faktor lain dikontrol. Kunjungan web, misalnya, tampak menurunkan belanja (r = −0,498). Setelah pendapatan dan jumlah anak dikontrol, arahnya berbalik menjadi positif (r parsial = +0,160). Log pembersihan data juga ada di sini.

![Empat temuan utama dengan angka sebelum dan sesudah faktor lain dikontrol](assets/readme/temuan.webp)

### Tampilan di HP

![Tiga layar HP: filter dan angka utama, funnel respons, dan respons kampanye](assets/readme/hp.webp)

## Menjalankan di komputer sendiri

```bash
git clone https://github.com/Cahyo-Wisanggeni/santapan-nusantara-bi-dashboard.git
cd santapan-nusantara-bi-dashboard
pip install -r requirements.txt
streamlit run app.py
```

Aplikasi terbuka di `http://localhost:8501`. Sudah diuji di Python 3.13 dengan Streamlit 1.50 dan 1.69.

## Data

| Tahap | Baris | Keterangan |
|---|---:|---|
| Data mentah | 2.242 | `marketing_campaign_peserta.csv` |
| Setelah duplikat dihapus | 2.240 | 2 duplikat identik dihapus, konflik ID 3972 dipisahkan |
| Data yang dianalisis | 2.228 | 12 baris dengan nilai tidak wajar dikeluarkan |

Repo ini hanya memuat data yang dianalisis. Alasan dan hasil cek setiap langkah pembersihan tercatat di `data/data_cleaning_log.csv` (17 catatan).

## Struktur repo

```text
app.py                             Aplikasi Streamlit
assets/style.css                   Gaya tampilan
assets/readme/                     Gambar untuk README
.streamlit/config.toml             Tema warna dan font
data/data_analitik_pelanggan.csv   Data pelanggan yang dianalisis
data/data_cleaning_log.csv         Log pembersihan data
data/metrics_summary.json          Hasil uji korelasi dan regresi
```

## Deploy ke Streamlit Community Cloud

| Pengaturan | Isi |
|---|---|
| Repository | `Cahyo-Wisanggeni/santapan-nusantara-bi-dashboard` |
| Branch | `main` |
| Main file path | `app.py` |

## Batasan

- Hubungan antarvariabel di sini berupa korelasi. Untuk membuktikan sebab akibat perlu eksperimen acak (A/B test).
- Kartu temuan dan tabel korelasi memakai semua pelanggan, jadi angkanya tidak berubah saat filter dipakai.
- Korelasi dan regresi memakai 2.202 pelanggan yang data pendapatannya ada. Sebanyak 26 pelanggan lainnya memakai pendapatan hasil imputasi.
