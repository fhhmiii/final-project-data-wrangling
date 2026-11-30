"""Modul cleaning proyek Hotel Booking (Data Wrangling, Task C2 & C4)."""
import re
import numpy as np
import pandas as pd


def ke_string(s):
    """float (mis. agent 9.0) -> '9' supaya bisa digabung dengan label teks."""
    if pd.api.types.is_float_dtype(s):
        s = s.astype("Int64")
    return s.astype("string")


def normalisasi_nama(c):
    """IsCanceled -> is_canceled."""
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", c).lower()


def siapkan_tabel(t, nama_hotel):
    """Rapikan tabel H1/H2 mentah supaya strukturnya sama dengan data gabungan."""
    t = t.copy()
    t.columns = [normalisasi_nama(c) for c in t.columns]
    for c in t.columns:
        if pd.api.types.is_object_dtype(t[c]) or pd.api.types.is_string_dtype(t[c]):
            t[c] = t[c].str.strip()                   # buang spasi sisa
    t = t.replace({"NULL": np.nan})                   # teks 'NULL' -> NaN asli
    for c in ["agent", "company"]:
        t[c] = pd.to_numeric(t[c])
    t.insert(0, "hotel", nama_hotel)
    return t


def bangun_hotel_gab(h1, h2):
    """Concat Resort (H1) + City (H2)."""
    return pd.concat([siapkan_tabel(h1, "Resort Hotel"),
                      siapkan_tabel(h2, "City Hotel")], ignore_index=True)


def tanggal_datang(d):
    """Gabung tahun + nama bulan + hari -> datetime."""
    return pd.to_datetime(
        d["arrival_date_year"].astype(str) + "-" + d["arrival_date_month"] + "-" +
        d["arrival_date_day_of_month"].astype(str), format="%Y-%B-%d")


def clean_hotel(df_in, drop_duplicates=True):
    """Pipeline cleaning. Return (data_bersih, log_jumlah_baris)."""
    d = df_in.copy()
    if "source_row_id" not in d.columns:                # jejak ke baris data mentah
        d.insert(0, "source_row_id", df_in.index.to_numpy())
    log = [("awal", len(d))]

    # 1) Flag dibuat SEBELUM imputasi (info "dulunya kosong" tidak boleh hilang)
    d["has_agent"] = d["agent"].notna()
    d["has_company"] = d["company"].notna()

    # 2) Missing values (keputusan C1)
    d["children"] = d["children"].fillna(0).astype(int)
    d["country"] = d["country"].fillna("Unknown")
    d["agent"] = ke_string(d["agent"]).fillna("No Agent")
    d["company"] = ke_string(d["company"]).fillna("No Company")

    # 3) Standardisasi string & kategori
    for c in d.columns:
        if pd.api.types.is_object_dtype(d[c]) or pd.api.types.is_string_dtype(d[c]):
            d[c] = d[c].str.strip()
    d["meal"] = d["meal"].replace("Undefined", "SC")
    d["country"] = d["country"].replace({"CN": "CHN"})

    # 4) Konversi tipe data (+ flag riwayat tamu dihitung selagi is_repeated_guest masih 0/1)
    d["reservation_status_date"] = pd.to_datetime(d["reservation_status_date"])
    riwayat = d["previous_cancellations"] + d["previous_bookings_not_canceled"]
    d["has_prior_history"] = riwayat > 0
    d["repeat_flag_conflict"] = (((d["is_repeated_guest"] == 1) & (riwayat == 0)) |
                                 ((d["is_repeated_guest"] == 0) & (riwayat > 0)))
    d["is_canceled"] = d["is_canceled"].astype(bool)
    d["is_repeated_guest"] = d["is_repeated_guest"].astype(bool)

    # 5) Flag untuk data valid-tapi-tidak-biasa (dihitung sebelum ada baris di-drop)
    total_tamu = d["adults"] + d["children"] + d["babies"]
    total_malam = d["stays_in_weekend_nights"] + d["stays_in_week_nights"]
    tgl_datang = tanggal_datang(d)
    tgl_checkout = tgl_datang + pd.to_timedelta(total_malam, unit="D")
    d["is_zero_night"] = total_malam == 0
    d["is_zero_adr"] = d["adr"] == 0
    d["is_large_group"] = (d["adults"] > 10) | (d["children"] >= 10)
    d["status_date_mismatch"] = (
        ((d["reservation_status"] == "Check-Out") & (d["reservation_status_date"] != tgl_checkout)) |
        ((d["reservation_status"] == "No-Show") & (d["reservation_status_date"] != tgl_datang)))

    # 6) Drop genuine error (dihitung per aturan supaya bisa dicocokkan dengan issue log)
    aturan = {
        "adr < 0": d["adr"] < 0,
        "adr > 1000": d["adr"] > 1000,
        "total tamu == 0": total_tamu == 0,
        "babies >= 9": d["babies"] >= 9,
        "segment/channel Undefined": (d["market_segment"] == "Undefined") | (d["distribution_channel"] == "Undefined"),
    }
    for nama, m in aturan.items():
        log.append((f"aturan: {nama}", int(m.sum())))
    error = pd.concat(list(aturan.values()), axis=1).any(axis=1)
    d = d[~error]
    log.append(("setelah drop invalid/outlier (unik)", len(d)))

    # 7) Duplikat eksak (source_row_id TIDAK ikut dibandingkan, kalau ikut tidak akan ada duplikat)
    if drop_duplicates:
        kolom = [c for c in d.columns if c != "source_row_id"]
        d = d.drop_duplicates(subset=kolom)
        log.append(("setelah drop duplikat", len(d)))

    return d.reset_index(drop=True), pd.DataFrame(log, columns=["tahap", "jumlah"])
