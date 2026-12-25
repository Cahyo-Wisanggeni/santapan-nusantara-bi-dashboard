# Dashboard Pemasaran Pelanggan

Dashboard Streamlit untuk membaca perilaku 2.228 pelanggan PT Santapan Nusantara Retail: siapa yang belanjanya paling besar, kampanye mana yang balik modal, dan kanal mana yang bernilai tinggi.

**Buka aplikasi:** https://cahyowisanggeni-dashboard-santapan-nusantara.streamlit.app/

Jika aplikasinya sedang tidur, klik tombol untuk membangunkannya dan tunggu sebentar.

![Halaman ringkasan: respons kampanye 14,86% di bawah ambang impas 27,27%, enam filter, funnel konversi, dan tren per bulan pendaftaran](assets/readme/ringkasan.webp)

Proyek ini dibuat untuk sertifikasi Data Analyst LSP TIK Global (Skema `TIKGLOBAL/LSP-0017/SKM/2024`, Modul 6).

## Temuan utama

| Pertanyaan | Jawaban dari data |
|---|---|
| Apakah kampanye terakhir balik modal? | Belum. Respons 14,86%, sedangkan titik impasnya 27,27%. Selisih bersihnya −3.043 unit. |
| Siapa yang layak ditarget? | Segmen VIP Tanpa Anak. Responsnya 31,80% dengan surplus 260 unit. |
| Dari mana belanja berasal? | VIP Tanpa Anak hanya 23,4% pelanggan, tetapi menyumbang 55,4% belanja. |
| Produk apa yang dominan? | Wines dan Meat, 77,7% dari total belanja. |
| Kanal mana yang bernilai tinggi? | Katalog, +69,31 belanja per transaksi. Toko +31,38 dan web +29,42. |

Titik impas memakai biaya kontak 3 dan hasil 11 per respons, sesuai kolom `Z_CostContact` dan `Z_Revenue`.

## Isi dashboard

### Filter interaktif

Ada enam filter: periode pendaftaran, segmen, pendidikan, status anak, usia, dan status pernikahan. Contoh di bawah memilih segmen VIP Tanpa Anak, dan hasil kampanye berubah dari defisit menjadi surplus. Data hasil filter bisa diunduh sebagai CSV.

![Filter segmen VIP Tanpa Anak aktif: respons 31,80% melewati ambang impas, selisih bersih +260](assets/readme/filter-vip.webp)

### Ringkasan Eksekutif 4P

Berisi funnel konversi, tren per bulan pendaftaran, pangsa belanja per produk beserta kumulatifnya, respons enam kampanye, dan perbandingan antarsegmen.

![Tiga grafik batang: belanja per kategori produk, respons enam kampanye terhadap ambang impas, dan belanja serta respons per segmen](assets/readme/4p.webp)

### Analisis 4P & Segmentasi

Menampilkan median belanja menurut pendidikan dan status anak, jumlah transaksi per kanal, sebaran pendapatan terhadap belanja, dan tabel profil empat segmen K-Means.

![Median belanja menurut pendidikan dan status anak, transaksi per kanal dan segmen, serta sebaran pendapatan terhadap belanja](assets/readme/analisis.webp)

### Korelasi, Confounder & Audit Data

Memeriksa apakah sebuah hubungan tetap ada setelah faktor lain dikontrol. Contohnya, kunjungan web tampak menurunkan belanja (r = −0,498). Setelah pendapatan dan jumlah anak dikontrol, arahnya berbalik (r parsial = +0,160). Tab ini juga memuat log pembersihan data.

![Empat temuan utama dengan angka sebelum dan sesudah confounder dikontrol](assets/readme/temuan.webp)

### Tampilan di HP

![Tiga layar HP: filter dan angka utama, funnel konversi, dan respons kampanye](assets/readme/hp.webp)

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
| Data analitik | 2.228 | 12 baris dengan error domain kritis dikeluarkan |

Repo ini hanya memuat data analitik. Setiap keputusan pembersihan tercatat di `data/data_cleaning_log.csv` (17 catatan).

## Struktur repo

```text
app.py                             Aplikasi Streamlit
assets/style.css                   Gaya tampilan
assets/readme/                     Gambar untuk README
.streamlit/config.toml             Tema warna dan font
data/data_analitik_pelanggan.csv   Data pelanggan yang sudah bersih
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

- Hubungan antarvariabel di dashboard ini adalah korelasi. Tanpa eksperimen acak (A/B test), hasilnya belum membuktikan sebab akibat.
- Kartu temuan dan tabel korelasi dihitung dari seluruh basis pelanggan, jadi angkanya tidak ikut berubah saat filter dipakai.
- Korelasi dan regresi memakai 2.202 pelanggan yang punya data pendapatan asli.
