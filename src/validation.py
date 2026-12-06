"""Modul validasi otomatis dan metrik kualitas data (Data Wrangling, Task D)."""
from pathlib import Path
import numpy as np
import pandas as pd

EXPECTED_CLEAN_COLS = [
    "booking_id", "source_row_id", "hotel", "is_canceled", "lead_time",
    "arrival_date_year", "arrival_date_month", "arrival_date_week_number",
    "arrival_date_day_of_month", "stays_in_weekend_nights", "stays_in_week_nights",
    "adults", "children", "babies", "meal", "country", "market_segment",
    "distribution_channel", "is_repeated_guest", "previous_cancellations",
    "previous_bookings_not_canceled", "reserved_room_type", "assigned_room_type",
    "booking_changes", "deposit_type", "agent", "company", "days_in_waiting_list",
    "customer_type", "adr", "required_car_parking_spaces",
    "total_of_special_requests", "reservation_status", "reservation_status_date",
    "has_agent", "has_company", "has_prior_history", "repeat_flag_conflict",
    "is_zero_night", "is_zero_adr", "is_large_group", "status_date_mismatch",
    "total_guests", "total_nights", "is_family", "realized_revenue",
    "lead_time_group", "arrival_date", "checkout_date", "booking_date",
    "arrival_weekday", "arrival_ym",
]
EXPECTED_FAKTA_COLS = EXPECTED_CLEAN_COLS + ["rev_bulanan", "n_checkout", "share_rev_bulan"]
EXPECTED_DIM_COLS = ["hotel", "arrival_ym", "rev_bulanan", "n_checkout"]

DATE_COLS = ["reservation_status_date", "arrival_date", "checkout_date", "booking_date"]
BOOL_COLS = [
    "is_canceled", "is_repeated_guest", "has_agent", "has_company",
    "has_prior_history", "repeat_flag_conflict", "is_zero_night",
    "is_zero_adr", "is_large_group", "status_date_mismatch", "is_family",
]
INT_COLS = [
    "source_row_id", "lead_time", "arrival_date_year", "arrival_date_week_number",
    "arrival_date_day_of_month", "stays_in_weekend_nights", "stays_in_week_nights",
    "adults", "children", "babies", "previous_cancellations",
    "previous_bookings_not_canceled", "booking_changes", "days_in_waiting_list",
    "required_car_parking_spaces", "total_of_special_requests",
    "total_guests", "total_nights",
]
FLOAT_COLS = ["adr", "realized_revenue"]


def _make_result(check_id, category, check_name, passed, detail):
    return {
        "check_id": check_id,
        "category": category,
        "check_name": check_name,
        "status": "PASS" if bool(passed) else "FAIL",
        "detail": detail,
    }


def _to_datetime(series):
    if pd.api.types.is_datetime64_any_dtype(series):
        return series
    return pd.to_datetime(series, errors="coerce")


def check_required_columns(df_clean, df_fakta, dim_bulan):
    """VAL-01: Pastikan seluruh kolom wajib tersedia di ketiga tabel hasil."""
    miss_clean = set(EXPECTED_CLEAN_COLS) - set(df_clean.columns)
    miss_fakta = set(EXPECTED_FAKTA_COLS) - set(df_fakta.columns)
    miss_dim = set(EXPECTED_DIM_COLS) - set(dim_bulan.columns)
    passed = not (miss_clean or miss_fakta or miss_dim)
    detail = (
        f"clean={len(df_clean.columns)} kolom, fakta={len(df_fakta.columns)} kolom, "
        f"dim={len(dim_bulan.columns)} kolom (missing={len(miss_clean)+len(miss_fakta)+len(miss_dim)})"
    )
    return _make_result("VAL-01", "Schema", "Required columns exist", passed, detail)


def check_no_missing(df_clean, df_fakta, dim_bulan):
    """VAL-02: Pastikan tidak ada nilai NaN/null tersisa pada tabel hasil."""
    n_clean = int(df_clean.isna().sum().sum())
    n_fakta = int(df_fakta.isna().sum().sum())
    n_dim = int(dim_bulan.isna().sum().sum())
    passed = (n_clean + n_fakta + n_dim) == 0
    detail = f"nulls: clean={n_clean}, fakta={n_fakta}, dim={n_dim}"
    return _make_result("VAL-02", "Completeness", "Zero missing values", passed, detail)


def check_data_types(df_fakta, require_datetime_dtype=False):
    """VAL-03: Pastikan tipe data numerik, boolean, ID string, dan tanggal sesuai."""
    bad_bool = [c for c in BOOL_COLS if not pd.api.types.is_bool_dtype(df_fakta[c])]
    bad_int = [c for c in INT_COLS if not pd.api.types.is_integer_dtype(df_fakta[c])]
    bad_float = [c for c in FLOAT_COLS if not pd.api.types.is_float_dtype(df_fakta[c])]
    bad_id = [
        c for c in ["booking_id", "agent", "company"]
        if not (pd.api.types.is_string_dtype(df_fakta[c]) or pd.api.types.is_object_dtype(df_fakta[c]))
    ]
    bad_dates = []
    for c in DATE_COLS:
        if require_datetime_dtype and not pd.api.types.is_datetime64_any_dtype(df_fakta[c]):
            bad_dates.append(f"{c}(not datetime64)")
        elif _to_datetime(df_fakta[c]).isna().any():
            bad_dates.append(f"{c}(NaT)")

    passed = not (bad_bool or bad_int or bad_float or bad_id or bad_dates)
    issues = bad_bool + bad_int + bad_float + bad_id + bad_dates
    detail = "Semua tipe bool/int/float/string/datetime valid" if passed else f"Mismatch: {issues}"
    return _make_result("VAL-03", "Data Types", "Data types and date parsing valid", passed, detail)


def check_domain_constraints(df_fakta):
    """VAL-04: Pastikan seluruh nilai memenuhi aturan domain dan kategori standar."""
    checks = {
        "adr_0_1000": bool(df_fakta["adr"].between(0, 1000).all()),
        "total_guests_pos": bool((df_fakta["total_guests"] > 0).all()),
        "babies_lt_9": bool((df_fakta["babies"] < 9).all()),
        "total_nights_nonneg": bool((df_fakta["total_nights"] >= 0).all()),
        "realized_rev_nonneg": bool((df_fakta["realized_revenue"] >= 0).all()),
        "no_meal_undefined": bool((df_fakta["meal"] != "Undefined").all()),
        "no_seg_undefined": bool((df_fakta["market_segment"] != "Undefined").all()),
        "no_ch_undefined": bool((df_fakta["distribution_channel"] != "Undefined").all()),
        "no_country_CN": bool("CN" not in set(df_fakta["country"])),
        "valid_hotel": bool(set(df_fakta["hotel"]).issubset({"City Hotel", "Resort Hotel"})),
        "valid_status": bool(set(df_fakta["reservation_status"]).issubset({"Check-Out", "Canceled", "No-Show"})),
    }
    failed = [k for k, v in checks.items() if not v]
    passed = len(failed) == 0
    detail = f"{len(checks) - len(failed)}/{len(checks)} aturan domain terpenuhi" if passed else f"Gagal: {failed}"
    return _make_result("VAL-04", "Domain", "Values satisfy domain constraints", passed, detail)


def check_uniqueness(df_clean, dim_bulan):
    """VAL-05: Pastikan primary/surrogate key unik dan tidak ada duplikat eksak."""
    id_unik = bool(df_clean["booking_id"].is_unique)
    src_unik = bool(df_clean["source_row_id"].is_unique)
    kolom_isi = [c for c in df_clean.columns if c not in ("booking_id", "source_row_id")]
    n_dup = int(df_clean.duplicated(subset=kolom_isi).sum())
    dim_unik = int(dim_bulan.duplicated(subset=["hotel", "arrival_ym"]).sum()) == 0
    passed = id_unik and src_unik and (n_dup == 0) and dim_unik
    detail = f"booking_id_unique={id_unik}, source_row_id_unique={src_unik}, exact_dup={n_dup}, dim_key_unique={dim_unik}"
    return _make_result("VAL-05", "Uniqueness", "Identifiers and records unique", passed, detail)


def check_derived_consistency(df_fakta):
    """VAL-06: Pastikan variabel turunan konsisten terhadap variabel pembentuknya."""
    tgl_datang = _to_datetime(df_fakta["arrival_date"])
    tgl_checkout = _to_datetime(df_fakta["checkout_date"])
    tgl_booking = _to_datetime(df_fakta["booking_date"])

    guest_ok = bool((df_fakta["total_guests"] == (df_fakta["adults"] + df_fakta["children"] + df_fakta["babies"])).all())
    night_ok = bool((df_fakta["total_nights"] == (df_fakta["stays_in_weekend_nights"] + df_fakta["stays_in_week_nights"])).all())
    fam_ok = bool((df_fakta["is_family"] == ((df_fakta["children"] + df_fakta["babies"]) > 0)).all())

    expected_rev = np.where(
        df_fakta["reservation_status"] == "Check-Out",
        df_fakta["adr"] * df_fakta["total_nights"],
        0.0,
    )
    rev_ok = bool(np.allclose(df_fakta["realized_revenue"], expected_rev))
    co_ok = bool((tgl_checkout == (tgl_datang + pd.to_timedelta(df_fakta["total_nights"], unit="D"))).all())
    bk_ok = bool((tgl_booking == (tgl_datang - pd.to_timedelta(df_fakta["lead_time"], unit="D"))).all())
    cancel_ok = bool((
        ((df_fakta["is_canceled"]) & (df_fakta["reservation_status"].isin(["Canceled", "No-Show"]))) |
        ((~df_fakta["is_canceled"]) & (df_fakta["reservation_status"] == "Check-Out"))
    ).all())

    checks = {
        "total_guests": guest_ok, "total_nights": night_ok, "is_family": fam_ok,
        "realized_revenue": rev_ok, "checkout_date": co_ok, "booking_date": bk_ok,
        "is_canceled_status": cancel_ok,
    }
    failed = [k for k, v in checks.items() if not v]
    passed = len(failed) == 0
    detail = f"{len(checks) - len(failed)}/{len(checks)} aturan konsistensi turunan cocok" if passed else f"Gagal: {failed}"
    return _make_result("VAL-06", "Consistency", "Derived variables internally consistent", passed, detail)


def check_integration_integrity(df_clean, df_fakta, dim_bulan):
    """VAL-07: Pastikan merge tabel fakta & dimensi mempertahankan struktur dan total share=1."""
    row_match = len(df_fakta) == len(df_clean)
    merge_nonnull = int(df_fakta[["rev_bulanan", "n_checkout", "share_rev_bulan"]].isna().sum().sum()) == 0
    stay = df_fakta[(df_fakta["reservation_status"] == "Check-Out") & (df_fakta["rev_bulanan"] > 0)]
    share_sum = stay.groupby(["hotel", "arrival_ym"])["share_rev_bulan"].sum()
    share_ok = bool(np.allclose(share_sum, 1.0))

    recomp = (
        df_clean[df_clean["reservation_status"] == "Check-Out"]
        .groupby(["hotel", "arrival_ym"])
        .agg(rev_bulanan=("realized_revenue", "sum"), n_checkout=("booking_id", "size"))
        .reset_index()
        .sort_values(["hotel", "arrival_ym"])
        .reset_index(drop=True)
    )
    dim_sorted = dim_bulan.sort_values(["hotel", "arrival_ym"]).reset_index(drop=True)
    dim_ok = (
        len(recomp) == len(dim_sorted)
        and bool((recomp["hotel"] == dim_sorted["hotel"]).all())
        and bool((recomp["arrival_ym"] == dim_sorted["arrival_ym"]).all())
        and bool((recomp["n_checkout"] == dim_sorted["n_checkout"]).all())
        and bool(np.allclose(recomp["rev_bulanan"], dim_sorted["rev_bulanan"]))
    )

    passed = row_match and merge_nonnull and share_ok and dim_ok
    detail = (
        f"rows={len(df_fakta)}=={len(df_clean)}, dim_groups={len(dim_bulan)}, "
        f"share_sum_1={share_ok}, dim_recomputed_match={dim_ok}"
    )
    return _make_result("VAL-07", "Integration", "Merge preserves structure and totals", passed, detail)


def check_reproducibility(df_fakta_saved, df_fakta_repro, dim_saved, dim_repro):
    """VAL-08: Pastikan eksekusi ulang dari data mentah menghasilkan output identik."""
    shape_ok = (df_fakta_saved.shape == df_fakta_repro.shape) and (dim_saved.shape == dim_repro.shape)
    if not shape_ok:
        return _make_result(
            "VAL-08", "Reproducibility", "Pipeline reproduces saved processed data",
            False, f"Shape beda: saved={df_fakta_saved.shape} vs repro={df_fakta_repro.shape}"
        )

    a = df_fakta_saved.copy()
    b = df_fakta_repro.copy()
    for c in DATE_COLS:
        a[c] = _to_datetime(a[c])
        b[c] = _to_datetime(b[c])
    for c in ["agent", "company", "booking_id", "lead_time_group"]:
        a[c] = a[c].astype(str)
        b[c] = b[c].astype(str)

    try:
        pd.testing.assert_frame_equal(a, b, check_dtype=False, rtol=1e-5, atol=1e-8)
        pd.testing.assert_frame_equal(
            dim_saved.sort_values(["hotel", "arrival_ym"]).reset_index(drop=True),
            dim_repro.sort_values(["hotel", "arrival_ym"]).reset_index(drop=True),
            check_dtype=False, rtol=1e-5, atol=1e-8,
        )
        passed = True
        detail = f"Output identik dari data/raw/: {b.shape[0]} baris x {b.shape[1]} kolom, {len(dim_repro)} baris dimensi"
    except AssertionError as exc:
        passed = False
        detail = str(exc)[:200]
    return _make_result("VAL-08", "Reproducibility", "Pipeline reproduces saved processed data", passed, detail)


def run_validation_suite(df_clean, df_fakta, dim_bulan, df_fakta_repro=None, dim_repro=None, require_datetime_dtype=False):
    """Jalankan seluruh pengecekan validasi dan kembalikan DataFrame PASS/FAIL."""
    results = [
        check_required_columns(df_clean, df_fakta, dim_bulan),
        check_no_missing(df_clean, df_fakta, dim_bulan),
        check_data_types(df_fakta, require_datetime_dtype=require_datetime_dtype),
        check_domain_constraints(df_fakta),
        check_uniqueness(df_clean, dim_bulan),
        check_derived_consistency(df_fakta),
        check_integration_integrity(df_clean, df_fakta, dim_bulan),
    ]
    if df_fakta_repro is not None and dim_repro is not None:
        results.append(check_reproducibility(df_fakta, df_fakta_repro, dim_bulan, dim_repro))
    return pd.DataFrame(results)


def compute_quality_metrics(df_clean):
    """Hitung 5 indikator kualitas data dengan definisi identik terhadap Task B."""
    total_sel = df_clean.shape[0] * df_clean.shape[1]
    total_missing = int(df_clean.isna().sum().sum())
    completeness = (1 - total_missing / total_sel) * 100

    kolom_isi = [c for c in df_clean.columns if c not in ("booking_id", "source_row_id")]
    dup_exact = int(df_clean.duplicated(subset=kolom_isi).sum())
    uniqueness = (1 - dup_exact / len(df_clean)) * 100

    total_tamu = df_clean["adults"] + df_clean["children"] + df_clean["babies"]
    valid = (
        (df_clean["adr"] >= 0)
        & (df_clean["adr"] <= 1000)
        & (total_tamu > 0)
        & (df_clean["market_segment"] != "Undefined")
        & (df_clean["distribution_channel"] != "Undefined")
    )
    validity = valid.mean() * 100

    tgl_datang = _to_datetime(df_clean["arrival_date"])
    tgl_status = _to_datetime(df_clean["reservation_status_date"])
    tgl_checkout = _to_datetime(df_clean["checkout_date"])

    konsisten = (
        (((df_clean["is_canceled"]) & (df_clean["reservation_status"].isin(["Canceled", "No-Show"])))
         | ((~df_clean["is_canceled"]) & (df_clean["reservation_status"] == "Check-Out")))
        & ((df_clean["reservation_status"] != "Check-Out") | (tgl_status == tgl_checkout))
        & ((df_clean["reservation_status"] != "No-Show") | (tgl_status == tgl_datang))
        & (df_clean["country"].isin(["Unknown"]) | (df_clean["country"].str.len() == 3))
        & (df_clean["meal"] != "Undefined")
    )
    consistency = konsisten.mean() * 100

    prev_total = df_clean["previous_cancellations"] + df_clean["previous_bookings_not_canceled"]
    konsisten_riwayat = ~(
        ((df_clean["is_repeated_guest"]) & (prev_total == 0))
        | ((~df_clean["is_repeated_guest"]) & (prev_total > 0))
    )
    consistency_riwayat = konsisten_riwayat.mean() * 100

    return pd.DataFrame({
        "indikator": [
            "Completeness",
            "Uniqueness",
            "Validity",
            "Consistency",
            "Consistency (riwayat tamu)",
        ],
        "after_pct": [
            round(completeness, 2),
            round(uniqueness, 2),
            round(validity, 2),
            round(consistency, 2),
            round(consistency_riwayat, 2),
        ],
    })


def compare_quality_before_after(before_csv_path, df_clean):
    """Gabungkan metrik Before (Task B) dan After (Task D) lalu hitung selisihnya."""
    before_df = pd.read_csv(Path(before_csv_path))
    after_df = compute_quality_metrics(df_clean)
    comp = before_df.merge(after_df, on="indikator", how="inner")
    comp["delta_pp"] = (comp["after_pct"] - comp["before_pct"]).round(2)
    return comp
