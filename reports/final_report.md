# Laporan Proyek Data Wrangling: Analisis Permintaan dan Pembatalan Pemesanan Hotel


## Oleh 
# M. Khoiruz Zadit Taqwa - 5052251003
# Muhammad Fahmi Ma'arif - 5052251041


## 1. Pendahuluan dan Tujuan Analitis

Proyek ini menerapkan alur kerja *data wrangling* secara menyeluruh (*end-to-end*) pada dataset **Hotel Booking Demand** (Antonio, Almeida, & Nunes, 2019) yang mencakup reservasi pada dua jenis hotel di Portugal — **Resort Hotel (`H1`)** dan **City Hotel (`H2`)** — untuk periode kedatangan **Juli 2015 hingga Agustus 2017**.

Data pemesanan hotel mentah menyimpan berbagai masalah kualitas, antara lain nilai hilang struktural, ketidaksesuaian tipe data, label kategori yang tidak seragam, nilai ekstrem (*outlier*), konflik riwayat tamu, ketiadaan *primary key*, serta puluhan ribu baris duplikat eksak. Sebelum analisis eksploratif dilakukan, seluruh data diaudit, dibersihkan, ditransformasikan, diintegrasikan, dan divalidasi secara otomatis.

### Pertanyaan Analitis
1. **Q1 (Pola Musiman):** Bagaimana pola musiman (bulan dan tahun kedatangan) memengaruhi jumlah reservasi dan rata-rata tarif harian (`adr`) pada masing-masing tipe hotel?
2. **Q2 (Saluran, Segmen, dan Agen):** Saluran distribusi, segmen pasar, dan agen mana yang menyumbang reservasi terbanyak, dan bagaimana perbedaan tingkat pembatalan serta rata-rata `adr` di antara saluran tersebut?
3. **Q3 (Tamu Berulang vs Tamu Baru):** Apa perbedaan perilaku pemesanan antara tamu berulang (`is_repeated_guest = True`) dan tamu baru, dilihat dari *lead time*, lama menginap, tingkat pembatalan, dan tarif harian?

---

## 2. Deskripsi Dataset

### Data Mentah (`data/raw/`)
| File | Jumlah Baris | Jumlah Kolom | Keterangan |
|---|---:|---:|---|
| `H1.csv` | 40.060 | 31 | Data reservasi Resort Hotel (kolom PascalCase, tanpa kolom `hotel`) |
| `H2.csv` | 79.330 | 31 | Data reservasi City Hotel (kolom PascalCase, tanpa kolom `hotel`) |
| `hotels.csv` | 119.390 | 32 | Data gabungan `H1` + `H2` dengan kolom pembeda `hotel` (kolom snake_case) |

Setiap baris merepresentasikan satu catatan reservasi hotel (unit observasi) tanpa *primary key* bawaan. Dokumentasi lengkap seluruh 32 variabel awal tersedia pada [data_dictionary.csv](data_dictionary.csv).

### Data Hasil Proses (`data/processed/`)
| File | Jumlah Baris | Jumlah Kolom | Keterangan |
|---|---:|---:|---|
| `hotel_clean.csv` | 87.221 | 52 | Dataset bersih utama (*drop duplicate*), dilengkapi flag kualitas dan fitur turunan |
| `hotel_fakta.csv` | 87.221 | 55 | Tabel fakta hasil *merge* dengan tabel dimensi pendapatan bulanan (`rev_bulanan`, `n_checkout`, `share_rev_bulan`) |
| `dim_hotel_bulan.csv` | 52 | 4 | Tabel dimensi agregasi pendapatan bulanan per hotel (`Check-Out`) untuk 52 kombinasi `(hotel, arrival_ym)` |

---

## 3. Penilaian Kualitas Data (Task B)

Audit sistematis pada `119.390` baris mentah mengidentifikasi **19 isu kualitas** (`QI-01` s.d. `QI-19`) lintas 7 kategori masalah yang terdokumentasi di [quality_issue_log.csv](quality_issue_log.csv) dan [quality_metrics_before.csv](quality_metrics_before.csv).

Ringkasan temuan utama sebelum pembersihan:
- **Missing Values:** `company` kosong sebanyak **112.593 baris (94,31%)** dan `agent` sebanyak **16.340 baris (13,69%)** — keduanya bersifat struktural (*non-corporate* / pemesanan *Direct*). Sementara `country` kosong **488 baris (0,41%)** dan `children` kosong **4 baris (0,003%)**.
- **Duplicates:** Ditemukan **31.994 baris duplikat eksak (26,80%)** pada data mentah, didominasi segmen `Groups` dan `Offline TA/TO`.
- **Invalid Values & Outliers:** Ditemukan **189 baris unik *genuine error***, yaitu `adr < 0` (`-6,38`, 1 baris), `adr > 1000` (`5.400`, 1 baris), `total_tamu == 0` (180 baris), `babies >= 9` (2 baris), serta label `'Undefined'` pada `market_segment`/`distribution_channel` (5 baris unik). Sebaliknya, `total_nights == 0` (715 baris) dan `adr == 0` (1.959 baris) diklasifikasikan sebagai *valid unusual*.
- **Inconsistent Categories & Types:** Label `meal = 'Undefined'` (1.169 baris), kode negara 2 huruf `country = 'CN'` (1.279 baris), serta ketidaksesuaian tipe data pada `reservation_status_date`, `children`, `agent`, dan `company`.
- **Inconsistent Values & Structural Issues:** Konflik antara `is_repeated_guest` dan riwayat reservasi sebelumnya (`6.237 + 590` baris), selisih tanggal status (`28` baris), dan perbedaan penamaan kolom serta representasi `'NULL'` antara `H1`/`H2` dengan `hotels.csv`.

Visualisasi pendukung tahap audit tersimpan di [02_quality_indicators_before.png](../figures/02_quality_indicators_before.png), [02_missing_and_duplicates.png](../figures/02_missing_and_duplicates.png), dan [02_outliers_boxplot.png](../figures/02_outliers_boxplot.png).

---

## 4. Pembersihan, Transformasi, Integrasi, dan Sensitivitas (Task C)

Seluruh logika pemrosesan dienkapsulasi ke modul reusable [src/cleaning.py](../src/cleaning.py) dan [src/transformation.py](../src/transformation.py), dengan catatan keputusan di [treatment_log.csv](treatment_log.csv):

### 4.1 Perlakuan Nilai Hilang (C1) & Pembersihan Data (C2)
- **Imputasi & Flagging (sebelum imputasi):** Dibuat flag `has_agent` dan `has_company`, lalu nilai kosong diisi kategori eksplisit `'No Company'`, `'No Agent'`, dan `'Unknown'` untuk `country` (serta `0` untuk `children`). Uji perbandingan di C1 menunjukkan imputasi modus (`agent = 9`) menggeser *share* `agent 9` dari ~31% ke ~40% dan menurunkan *cancel rate* grupnya dari ~41,5% ke ~35,8%, sehingga kategori baru dipilih agar tidak mendistorsi statistik.
- **Standarisasi & Konversi Tipe:** Pemangkasan spasi (*strip*), `meal: 'Undefined' -> 'SC'`, `country: 'CN' -> 'CHN'`, konversi tanggal ke `datetime`, `is_canceled` dan `is_repeated_guest` ke `bool`, serta `agent`/`company` ke tipe string ID yang rapi (`'9.0'` → `'9'`).
- **Flag *Valid Unusual* & *Ambiguous*:** Baris valid tetapi tidak biasa tetap dipertahankan dengan penanda eksplisit: `is_zero_night`, `is_zero_adr`, `is_large_group`, `has_prior_history`, `repeat_flag_conflict`, dan `status_date_mismatch`.
- **Penghapusan *Genuine Error* & Duplikat:** Sebanyak **189 baris error unik** dan **31.980 baris duplikat eksak** (setelah standarisasi) dihapus pada dataset utama, menghasilkan **87.221 baris bersih**.

### 4.2 Transformasi & Integrasi Data (C3 & C4)
- **Feature Engineering:** Penambahan `total_guests`, `total_nights`, `is_family`, `realized_revenue` (`adr * total_nights` khusus `Check-Out`), `lead_time_group`, dan fitur waktu (`arrival_date`, `checkout_date`, `booking_date`, `arrival_weekday`, `arrival_ym`). Untuk kebutuhan pemodelan disiapkan fungsi `encode_and_scale()` (*one-hot encoding* + *z-score* & *min-max scaling*).
- **Integrasi Multi-Tabel:** Validasi penggabungan `H1` + `H2` melalui `bangun_hotel_gab()` terbukti identik (`87.221 x 41` pasca-cleaning), pembuatan *surrogate key* unik `booking_id`, agregasi tabel dimensi `dim_hotel_bulan` (52 kombinasi hotel-bulan), serta *merge* many-to-one (`validate="m:1"`) ke `hotel_fakta.csv` dengan `0` baris gagal *merge*.

### 4.3 Analisis Sensitivitas Duplikat (C5)
Pengujian membandingkan skenario **Drop Duplicates (87.221 baris)** vs **Retain Duplicates (119.201 baris)** (lihat [03_sensitivity_cancel_rate.png](../figures/03_sensitivity_cancel_rate.png) dan [03_cancel_rate_bulanan.png](../figures/03_cancel_rate_bulanan.png)):
- **Arah temuan tetap sama:** City Hotel memiliki *cancel rate* dan ADR lebih tinggi dibanding Resort Hotel di kedua skenario.
- **Besaran metrik sensitif:** Tingkat pembatalan agregat bergeser dari sekitar **27,5%** (Drop) menjadi **37,1%** (Retain), dan selisih *cancel rate* City–Resort melebar dari **~6,6 poin** menjadi **~14 poin**, karena 31.980 baris duplikat didominasi segmen `Groups` dan `Offline TA/TO` dengan *cancel rate* **63,1%**.
- Dataset utama menggunakan pendekatan konservatif **Drop Duplicates** untuk mencegah *double counting*, dengan skenario Retain didokumentasikan sebagai pembanding.

---

## 5. Validasi dan Perbandingan Kualitas Data (Task D)

Validasi otomatis menggunakan [src/validation.py](../src/validation.py) pada [04_validation_eda.ipynb](../notebooks/04_validation_eda.ipynb) menghasilkan status **`PASS` pada seluruh 8/8 pemeriksaan** ([validation_results.csv](validation_results.csv)):

| Check ID | Kategori | Pemeriksaan | Status | Ringkasan Hasil |
|---|---|---|---|---|
| `VAL-01` | Schema | Required columns exist | **PASS** | `clean=52`, `fakta=55`, `dim=4` kolom (`missing=0`) |
| `VAL-02` | Completeness | Zero missing values | **PASS** | `nulls`: `clean=0`, `fakta=0`, `dim=0` |
| `VAL-03` | Data Types | Data types and date parsing valid | **PASS** | Seluruh tipe `bool`/`int`/`float`/`string`/`datetime` valid |
| `VAL-04` | Domain | Values satisfy domain constraints | **PASS** | 11/11 aturan domain terpenuhi |
| `VAL-05` | Uniqueness | Identifiers and records unique | **PASS** | `booking_id` & `source_row_id` unik, `exact_dup=0`, `dim_key_unique=True` |
| `VAL-06` | Consistency | Derived variables internally consistent | **PASS** | 7/7 aturan konsistensi turunan cocok |
| `VAL-07` | Integration | Merge preserves structure and totals | **PASS** | `87.221` baris utuh, `52` grup dimensi, `share_sum_1=True` |
| `VAL-08` | Reproducibility | Pipeline reproduces saved processed data | **PASS** | Output identik dijalankan ulang langsung dari `data/raw/` |

### Perbandingan Kualitas Data (*Before vs After*)
Berdasarkan [quality_comparison.csv](quality_comparison.csv) dan grafik [04_quality_before_after.png](../figures/04_quality_before_after.png):

| Indikator Kualitas | Before (%) | After (%) | Perubahan (pp) |
|---|---:|---:|---:|
| Completeness | 96,61% | 100,00% | +3,39 pp |
| Uniqueness | 73,20% | 100,00% | +26,80 pp |
| Validity | 99,84% | 100,00% | +0,16 pp |
| Consistency | 97,93% | 99,97% | +2,04 pp |
| Consistency (riwayat tamu) | 94,28% | 97,53% | +3,25 pp |

---

## 6. Temuan Utama Eksploratif (Task E)

Analisis pada **87.221 reservasi tervalidasi** di `hotel_fakta.csv` menjawab ketiga pertanyaan analitis awal:

1. **Pola Musiman Volume & ADR Berbeda Antar-Hotel (Q1 — [04_eda_q1_musiman.png](../figures/04_eda_q1_musiman.png)):**
   - Kedua hotel mencapai puncak volume reservasi pada bulan **Agustus** (City Hotel: **6.572** booking; Resort Hotel: **4.666** booking) dan titik terendah pada **Januari** (City Hotel: **2.723**; Resort Hotel: **1.961**).
   - Fluktuasi tarif harian (`Check-Out`, `adr > 0`) jauh lebih tajam pada **Resort Hotel**, melonjak lebih dari 3 kali lipat dari **EUR 50,11** (Januari) ke **EUR 184,62** (Agustus), sedangkan **City Hotel** lebih stabil antara **EUR 85,60** (Januari) hingga **EUR 127,09** (Mei).
2. **Dominasi OTA dengan Risiko Pembatalan & ADR Tertinggi (Q2 — [04_eda_q2_saluran_segmen_agen.png](../figures/04_eda_q2_saluran_segmen_agen.png)):**
   - Saluran `TA/TO` dan segmen `Online TA` menyumbang volume reservasi terbesar sekaligus memiliki *cancel rate* dan rata-rata ADR tertinggi, sedangkan pemesanan `Direct`, `Corporate`, dan `'No Agent'` mencatat pembatalan jauh lebih rendah.
   - `Agent 9` menjadi agen tunggal terbesar (dengan *cancel rate* ~40%), sementara kategori `'No Agent'` berada di urutan kedua dengan pembatalan jauh lebih rendah.
3. **Tamu Berulang Jauh Lebih Loyal dengan *Lead Time* Singkat (Q3 — [04_eda_q3_repeated_guest.png](../figures/04_eda_q3_repeated_guest.png)):**
   - Meskipun porsinya hanya sekitar **~3,9%** dari total reservasi bersih, tamu berulang memiliki tingkat pembatalan jauh lebih rendah, *lead time* median hanya beberapa hari (jauh lebih mendadak dibanding tamu baru), durasi menginap sedikit lebih singkat, dan rata-rata ADR lebih rendah. Arah temuan tetap konsisten ketika baris berkonflik (`repeat_flag_conflict`) disaring.

Dampak keputusan preprocessing terhadap hasil analitis (E4) divisualisasikan pada [04_eda_preprocessing_impact.png](../figures/04_eda_preprocessing_impact.png).

---

## 7. Keterbatasan dan Kesimpulan

### Keterbatasan (*Limitations*) & Potensi Bias
1. **Ambiguitas Penghapusan Duplikat:** Tanpa `booking_id` asli, 31.980 baris duplikat eksak dihapus untuk mencegah *double counting*, sehingga pangsa segmen `Groups`/`Offline TA/TO` serta *cancel rate* agregat berpotensi lebih rendah jika sebagian duplikat merupakan *group block* nyata.
2. **Konflik Flag Tamu Berulang (`repeat_flag_conflict`):** Terdapat ketidakkonsistenan antara `is_repeated_guest` dan riwayat reservasi sebelumnya (`previous_*`) yang sengaja dipertahankan dengan flag agar tidak terjadi manipulasi sepihak.
3. **Estimasi Pendapatan & Kasus Khusus:** Transaksi gratis (`is_zero_adr`), durasi 0 malam (`is_zero_night`), dan selisih tanggal status (`status_date_mismatch`) dipertahankan agar transaksi nyata tidak hilang; `realized_revenue` hanya mengestimasi tarif kamar *check-out* dan tidak mencakup *fee* pembatalan *Non Refund* maupun pengeluaran non-kamar.
4. **Cakupan Generalisasi:** Data hanya berasal dari dua properti hotel di Portugal pada rentang 2015–2017.

### Kesimpulan
Pipeline *data wrangling* berhasil mentransformasikan `119.390` baris data mentah hotel menjadi dataset terstruktur dan tervalidasi (`87.221` baris fakta dan `52` baris dimensi bulanan) dengan peningkatan kelengkapan menjadi **100%**, keunikan **100%**, validitas **100%**, dan kelulusan **8/8 uji validasi otomatis (`PASS`)**. Secara analitis, strategi manajemen pendapatan dan mitigasi pembatalan perlu dibedakan berdasarkan karakteristik hotel (sensitivitas tarif musiman Resort Hotel yang ekstrem vs stabilitas City Hotel), saluran pemesanan (tingginya volume sekaligus risiko batal di `Online TA` / `Agent 9`), serta retensi tamu berulang yang terbukti jauh lebih loyal.
