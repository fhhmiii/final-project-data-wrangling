"""Modul transformation proyek Hotel Booking (Data Wrangling, Task C3 & C4)."""
import numpy as np
import pandas as pd
from src.cleaning import tanggal_datang


def add_features(d):
    """Feature construction + transformasi tanggal (C3 operasi 1 dan 2)."""
    t = d.copy()
    t["total_guests"] = t["adults"] + t["children"] + t["babies"]
    t["total_nights"] = t["stays_in_weekend_nights"] + t["stays_in_week_nights"]
    t["is_family"] = (t["children"] + t["babies"]) > 0
    # pendapatan hanya dihitung untuk tamu yang benar-benar check-out
    t["realized_revenue"] = np.where(t["reservation_status"] == "Check-Out",
                                     t["adr"] * t["total_nights"], 0.0)
    t["lead_time_group"] = pd.cut(
        t["lead_time"], bins=[-1, 7, 30, 90, 180, 365, np.inf],
        labels=["<=1 minggu", "<=1 bulan", "<=3 bulan", "<=6 bulan", "<=1 tahun", ">1 tahun"])

    t["arrival_date"] = tanggal_datang(t)
    t["checkout_date"] = t["arrival_date"] + pd.to_timedelta(t["total_nights"], unit="D")
    t["booking_date"] = t["arrival_date"] - pd.to_timedelta(t["lead_time"], unit="D")
    t["arrival_weekday"] = t["arrival_date"].dt.day_name()
    t["arrival_ym"] = t["arrival_date"].dt.strftime("%Y-%m")
    return t


def build_dim_hotel_bulan(df_final):
    """Bangun tabel dimensi pendapatan bulanan (Check-Out) lalu merge balik ke tabel fakta."""
    stay = df_final[df_final["reservation_status"] == "Check-Out"]
    dim_hotel_bulan = (stay.groupby(["hotel", "arrival_ym"])
                       .agg(rev_bulanan=("realized_revenue", "sum"),
                            n_checkout=("booking_id", "size"))
                       .reset_index())

    fakta = df_final.merge(dim_hotel_bulan, on=["hotel", "arrival_ym"], how="left", validate="m:1")
    fakta["share_rev_bulan"] = np.where(fakta["rev_bulanan"] > 0,
                                        fakta["realized_revenue"] / fakta["rev_bulanan"], 0.0)
    return dim_hotel_bulan, fakta


def encode_and_scale(df_t):
    """One-hot encoding dan scaling (z-score & min-max) pada salinan khusus pemodelan."""
    df_model = pd.get_dummies(df_t[["hotel", "deposit_type", "customer_type"]], drop_first=True)
    for c in ["lead_time", "adr"]:
        df_model[f"{c}_z"] = (df_t[c] - df_t[c].mean()) / df_t[c].std()
        df_model[f"{c}_mm"] = (df_t[c] - df_t[c].min()) / (df_t[c].max() - df_t[c].min())
    return df_model
