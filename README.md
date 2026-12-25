# Dashboard BI Pemasaran Pelanggan - PT Santapan Nusantara Retail

Dashboard Business Intelligence interaktif berbasis Streamlit untuk proyek sertifikasi Data Analyst (LSP TIK Global, Skema `TIKGLOBAL/LSP-0017/SKM/2024`, Modul 6).

**Buka aplikasi:** https://cahyowisanggeni-dashboard-santapan-nusantara.streamlit.app/

## Fitur Utama

1. **Ringkasan Eksekutif 4P**:
   - Filter interaktif lintas dimensi: Periode Pendaftaran (`Dt_Customer`), Segmen K-Means, Tingkat Pendidikan, Status Anak, Kelompok Usia, dan Status Pernikahan.
   - 6 kartu KPI dinamis dengan format angka Indonesia dan perhitungan ekonomi kampanye langsung (`Z_CostContact = 3`, `Z_Revenue = 11`, ambang impas `27,27%`).
   - Funnel konversi kampanye 3 tahap, tren kohort pendaftaran bulanan, analisis Pareto produk, performa 6 kampanye vs ambang impas, serta ringkasan belanja & respons per segmen K-Means.
2. **Analisis 4P & Segmentasi**:
   - Analisis People (median belanja menurut status anak dan pendidikan), Place (volume kanal vs kontribusi marginal OLS), hubungan Pendapatan Asli vs Total Belanja, dan tabel profil segmen dinamis.
3. **Korelasi, Confounder & Audit Data**:
   - Visualisasi interaktif Paradoks Simpson (`NumWebVisitsMonth` vs `Total_Spending`), 4 kartu insight & batas kausalitas, ringkasan uji korelasi mentah vs parsial (`n = 2.202` data pendapatan asli), serta log validasi dan tata kelola data (`2.242` -> `2.240` -> `2.228` baris).

## Menjalankan Secara Lokal

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deploy ke Streamlit Community Cloud

- **Repository**: `Cahyo-Wisanggeni/santapan-nusantara-bi-dashboard`
- **Branch**: `main`
- **Main file path**: `app.py`
