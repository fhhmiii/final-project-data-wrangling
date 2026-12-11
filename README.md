# Hotel Booking Demand — Data Wrangling & Exploratory Analysis

Proyek akhir mata kuliah **Teknik Sampling dan Data Wrangling** (S1 Sains Data, Institut Teknologi Sepuluh Nopember / ITS) berupa *end-to-end data wrangling* pada dataset pemesanan hotel (**Resort Hotel** & **City Hotel**) untuk mengaudit kualitas data, membersihkan dan mentransformasikan data secara reproduksibel, memvalidasi hasil secara otomatis, serta menjawab pertanyaan analitis bisnis berbasis bukti.

> **Kaggle Publication:** https://www.kaggle.com/code/zadittaqwa/notebook6cf83063a0  
> **Project Report:** [reports/final_report.md](reports/final_report.md)

---

## 1. Project Objectives

Tujuan utama proyek ini adalah menyiapkan dataset pemesanan hotel yang bersih, konsisten, tervalidasi, dan siap analisis melalui pipeline yang terdokumentasi dan reproduksibel, untuk menjawab tiga pertanyaan analitis berikut:

1. **Q1 (Pola Musiman):** Bagaimana pola musiman (bulan dan tahun kedatangan) memengaruhi jumlah reservasi dan rata-rata tarif harian (`adr`) pada masing-masing tipe hotel?
2. **Q2 (Saluran, Segmen, dan Agen):** Saluran distribusi, segmen pasar, dan agen mana yang menyumbang reservasi terbanyak, dan bagaimana perbedaan tingkat pembatalan serta rata-rata `adr` di antara saluran tersebut?
3. **Q3 (Tamu Berulang vs Tamu Baru):** Apa perbedaan perilaku pemesanan antara tamu berulang (`is_repeated_guest = True`) dan tamu baru, dilihat dari *lead time*, lama menginap, tingkat pembatalan, dan tarif harian?

---

## 2. Dataset Description

Dataset dipilih dari [Final Project Dataset Repository (DS-ITS)](https://github.com/neni1705/FinalProject_DataWrangling-DS-ITS/tree/488de37a5a559275194d62baa48812ce69d2307c/Dataset), yang bersumber dari dataset **Hotel Booking Demand** (Antonio, Almeida, & Nunes, 2019) untuk periode kedatangan **Juli 2015 – Agustus 2017**, dengan unit observasi 1 baris = 1 catatan reservasi hotel. Seluruh berkas data mentah asli dipertahankan tanpa modifikasi di direktori `data/raw/`.

### Data Mentah (`data/raw/`)
| File | Baris | Kolom | Deskripsi |
|---|---:|---:|---|
| `H1.csv` | 40.060 | 31 | Reservasi Resort Hotel (penamaan kolom *PascalCase*, tanpa kolom `hotel`) |
| `H2.csv` | 79.330 | 31 | Reservasi City Hotel (penamaan kolom *PascalCase*, tanpa kolom `hotel`) |
| `hotels.csv` | 119.390 | 32 | Gabungan `H1` + `H2` dengan kolom `hotel` dan penamaan *snake_case* |

### Data Hasil Proses (`data/processed/`)
| File | Baris | Kolom | Deskripsi |
|---|---:|---:|---|
| `hotel_clean.csv` | 87.221 | 52 | Dataset bersih utama (*drop duplicates*), lengkap dengan flag kualitas dan fitur turunan |
| `hotel_fakta.csv` | 87.221 | 55 | Tabel fakta hasil *merge* dengan tabel dimensi pendapatan bulanan |
| `dim_hotel_bulan.csv` | 52 | 4 | Tabel dimensi agregasi pendapatan bulanan (`Check-Out`) untuk 52 kombinasi `(hotel, arrival_ym)` |

### Struktur Repositori
```text
.
├── data/
│   ├── raw/                  # Dataset mentah (H1.csv, H2.csv, hotels.csv)
│   ├── interim/              # Salinan sementara untuk tahap cleaning & integrasi
│   └── processed/            # Dataset bersih & terintegrasi (hotel_clean.csv, hotel_fakta.csv, dim_hotel_bulan.csv)
├── figures/                  # Grafik audit kualitas, sensitivitas, validasi, dan EDA
├── notebooks/
│   ├── 01_data_understanding.ipynb
│   ├── 02_quality_assessment.ipynb
│   ├── 03_cleaning_transformation.ipynb
│   ├── 04_validation_eda.ipynb
│   └── 05_kaggle_publication.ipynb
├── reports/
│   ├── data_dictionary.csv
│   ├── quality_issue_log.csv
│   ├── quality_metrics_before.csv
│   ├── treatment_log.csv
│   ├── validation_results.csv
│   ├── quality_comparison.csv
│   └── final_report.md
├── src/
│   ├── cleaning.py           # Modul reusable pembersihan & integrasi H1/H2
│   ├── transformation.py     # Modul reusable feature engineering, dimensi bulanan, encoding/scaling
│   └── validation.py         # Suite validasi otomatis (VAL-01 s.d. VAL-08) & komparasi kualitas
├── .gitignore
├── README.md
└── requirements.txt
```

---

## 3. Methodology

Pipeline dikerjakan secara berurutan melalui lima tahap utama:

1. **Data Understanding (`01_data_understanding.ipynb`):** Profiling struktur file, tipe data, penyusunan kamus data ([reports/data_dictionary.csv](reports/data_dictionary.csv)), dan perumusan 3 pertanyaan analitis.
2. **Data Quality Assessment (`02_quality_assessment.ipynb`):** Audit 7 kategori kualitas data yang menghasilkan **19 isu terdokumentasi** (`QI-01` s.d. `QI-19` di [reports/quality_issue_log.csv](reports/quality_issue_log.csv)) serta metrik *baseline* ([reports/quality_metrics_before.csv](reports/quality_metrics_before.csv)).
3. **Cleaning, Transformation, Integration & Sensitivity (`03_cleaning_transformation.ipynb`, `src/cleaning.py`, `src/transformation.py`):**
   - **C1 (Missing Data):** Penambahan flag `has_agent`/`has_company` dan imputasi kategori eksplisit (`'No Company'`, `'No Agent'`, `'Unknown'`, dan `0` untuk `children`) guna mencegah distorsi statistik kategori modus.
   - **C2 (Cleaning):** Standarisasi (`meal: 'Undefined' -> 'SC'`, `country: 'CN' -> 'CHN'`), konversi tipe (`datetime`, `bool`, string ID), *flagging* kasus *valid unusual/ambiguous* (`is_zero_night`, `is_zero_adr`, `is_large_group`, `repeat_flag_conflict`, `status_date_mismatch`), penghapusan **189 baris *genuine error* unik**, dan penghapusan **31.980 duplikat eksak** pada dataset utama ([reports/treatment_log.csv](reports/treatment_log.csv)).
   - **C3–C4 (Transformation & Integration):** Pembentukan `total_guests`, `total_nights`, `is_family`, `realized_revenue`, `lead_time_group`, fitur tanggal, *surrogate key* `booking_id`, validasi penggabungan `H1 + H2`, serta *merge* many-to-one dengan `dim_hotel_bulan`.
   - **C5 (Sensitivity Analysis):** Perbandingan skenario *Drop Duplicates* (87.221 baris) vs *Retain Duplicates* (119.201 baris).
4. **Validation & EDA (`04_validation_eda.ipynb`, `src/validation.py`):** Uji reproduksibilitas penuh dari `data/raw/`, 8 pengecekan otomatis `PASS/FAIL` ([reports/validation_results.csv](reports/validation_results.csv)), evaluasi metrik *before vs after* ([reports/quality_comparison.csv](reports/quality_comparison.csv)), dan EDA untuk Q1–Q3.
5. **Public Publication (`05_kaggle_publication.ipynb`):** Notebook end-to-end publikasi di Kaggle dan dokumentasi GitHub.

---

## 4. Key Findings

### Peningkatan Kualitas Data (*Before vs After*)
Seluruh **8/8 pemeriksaan validasi otomatis (`VAL-01` s.d. `VAL-08`)** berstatus **`PASS`**, dengan peningkatan indikator kualitas:

| Indikator | Before | After | Perubahan |
|---|---:|---:|---:|
| Completeness | 96,61% | 100,00% | +3,39 pp |
| Uniqueness | 73,20% | 100,00% | +26,80 pp |
| Validity | 99,84% | 100,00% | +0,16 pp |
| Consistency | 97,93% | 99,97% | +2,04 pp |
| Consistency (riwayat tamu) | 94,28% | 97,53% | +3,25 pp |

### Temuan Analitis Utama (EDA)
1. **Musiman memengaruhi volume dan ADR secara berbeda antar-hotel (Q1):** Volume reservasi memuncak pada bulan **Agustus** (City Hotel: 6.572; Resort Hotel: 4.666) dan terendah pada **Januari** (City Hotel: 2.723; Resort Hotel: 1.961). Fluktuasi ADR (`Check-Out`, `adr > 0`) jauh lebih tajam pada **Resort Hotel** (melonjak dari **EUR 50,11** di Januari ke **EUR 184,62** di Agustus) dibanding **City Hotel** (**EUR 85,60** di Januari ke **EUR 127,09** di Mei).
2. **Dominasi OTA dengan risiko pembatalan tertinggi (Q2):** Saluran `TA/TO` dan segmen `Online TA` menyumbang volume reservasi terbesar sekaligus mencatat tingkat pembatalan dan rata-rata ADR tertinggi, sedangkan `Direct`, `Corporate`, dan `'No Agent'` jauh lebih stabil dengan pembatalan lebih rendah.
3. **Tamu berulang lebih loyal dan memesan lebih singkat (Q3):** Meski hanya ~3,9% dari dataset bersih, tamu berulang memiliki tingkat pembatalan jauh lebih rendah, *lead time* median jauh lebih pendek, lama menginap sedikit lebih singkat, dan rata-rata ADR lebih rendah dibanding tamu baru.
4. **Sensitivitas duplikat (C5):** Menghapus vs mempertahankan 31.980 duplikat eksak (didominasi segmen `Groups` dan `Offline TA/TO` dengan *cancel rate* 63,1%) tidak mengubah arah temuan City vs Resort, tetapi menggeser *cancel rate* agregat dari ~27,5% (Drop) menjadi ~37,1% (Retain).

---

## 5. Reproducibility Instructions

### Prasyarat
- Python 3.10+ (dikembangkan pada Python 3.13)
- Git

### Langkah Menjalankan Ulang Pipeline
1. **Clone repositori:**
   ```bash
   git clone https://github.com/fhhmiii/final-project-data-wrangling.git
   cd final-project-data-wrangling
   ```
2. **Buat environment & install dependensi:**
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .venv\Scripts\Activate.ps1
   # macOS/Linux:
   # source .venv/bin/activate

   pip install -r requirements.txt
   ```
3. **Jalankan notebook secara berurutan** dari folder `notebooks/` (gunakan *working directory* di dalam `notebooks/` karena seluruh path menggunakan relative path `../`):
   1. `notebooks/01_data_understanding.ipynb` — memahami struktur data & membuat `reports/data_dictionary.csv`
   2. `notebooks/02_quality_assessment.ipynb` — audit kualitas & menghasilkan `reports/quality_issue_log.csv`
   3. `notebooks/03_cleaning_transformation.ipynb` — cleaning, transformasi, integrasi (`src/cleaning.py`, `src/transformation.py`) & menghasilkan `data/processed/*`
   4. `notebooks/04_validation_eda.ipynb` — validasi otomatis `src/validation.py` (`PASS/FAIL`) & analisis eksploratif
   5. `notebooks/05_kaggle_publication.ipynb` *(opsional)* — notebook gabungan *end-to-end* untuk publikasi di Kaggle

---

## 6. Member Contributions

| Nama Anggota | NIM | Peran / Kontribusi |
|---|---|---|
| M. Khoiruz Zadit Taqwa | 5052251003 | Data Understanding (Task A), Cleaning, Transformation & Integration (Task C), Kaggle Publication & Documentation (Task F) |
| Muhammad Fahmi Ma'arif | 5052251041 | Data Quality Assessment (Task B), Data Validation & Reproducibility (Task D), EDA & Interpretation (Task E), GitHub Repository & Documentation (Task F) |

Kontribusi teknis masing-masing anggota terdokumentasi secara transparan melalui *commit history* pada repositori GitHub ini. Kedua anggota telah meninjau dan memahami keseluruhan alur kerja pipeline dari data mentah hingga validasi dan interpretasi hasil.

---

## 7. Publication Links

- **GitHub Repository:** https://github.com/fhhmiii/final-project-data-wrangling
- **Kaggle Notebook:** https://www.kaggle.com/code/zadittaqwa/notebook6cf83063a0

---

## 8. Academic Integrity, AI Disclosure & References

### Pengungkapan Penggunaan Alat Bantu AI (*AI-Assisted Tools Disclosure*)
Sesuai pedoman integritas akademik proyek, kelompok ini menggunakan alat bantu berbasis AI secara bertanggung jawab sebagai pendukung proses pengerjaan pada tahap-tahap berikut:

| Tahap / Bagian | Alat Bantu AI | Peran Penggunaan |
|---|---|---|
| Task A (Data Understanding) | ChatGPT (GPT) | *Brainstorming* ide eksplorasi awal dan perumusan pertanyaan analitis |
| Task B (Data Quality Assessment) | Gemini | Membantu menyusun kode notebook untuk mengidentifikasi dan mengaudit permasalahan kualitas data |
| Task C (Cleaning & Transformation) | Claude | Membantu menulis kode notebook untuk menangani permasalahan kualitas data yang ditemukan pada Task B |
| Task D (Data Validation & Reproducibility) | Gemini | Membantu menulis kode validasi otomatis dan perbandingan indikator kualitas data *before* vs *after* |
| Task E (EDA & Interpretation) | Gemini | Membantu menulis kode visualisasi untuk analisis eksploratif (EDA) |
| Task F (Kaggle Publication) | Claude | Membantu menggabungkan rangkaian notebook dari Task A hingga Task E menjadi notebook publikasi Kaggle |
| Dokumentasi & Penyajian | Gemini | Membantu merapikan penulisan dan struktur Markdown pada dokumentasi proyek |

Seluruh kode, keputusan metodologis, keluaran validasi otomatis, serta temuan analitis telah dijalankan, diverifikasi, dan dipahami sepenuhnya oleh kedua anggota kelompok tanpa fabrikasi data maupun hasil.

### Referensi & Sumber Data
- **Repositori Dataset Mata Kuliah:** [FinalProject_DataWrangling-DS-ITS — Dataset](https://github.com/neni1705/FinalProject_DataWrangling-DS-ITS/tree/488de37a5a559275194d62baa48812ce69d2307c/Dataset)
- **Sumber Dataset Asli:** Antonio, N., de Almeida, A., & Nunes, L. (2019). *Hotel booking demand datasets*. Data in Brief, 22, 41–49. https://doi.org/10.1016/j.dib.2018.11.126
