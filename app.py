from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="Dashboard Pemasaran Pelanggan | PT Santapan Nusantara Retail",
    layout="wide",
    initial_sidebar_state="collapsed",
)

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATA_CSV = DATA_DIR / "data_analitik_pelanggan.csv"
CLEANING_LOG_CSV = DATA_DIR / "data_cleaning_log.csv"
METRICS_JSON = DATA_DIR / "metrics_summary.json"

MIN_DATE = date(2012, 7, 30)
MAX_DATE = date(2014, 6, 29)
BREAKEVEN_RATE = 3.0 / 11.0 * 100.0  # 27.2727%

SEGMENT_ORDER = [
    "VIP Tanpa Anak",
    "Keluarga Mapan Omnichannel",
    "Keluarga Besar Pemburu Diskon",
    "Pembeli Hemat Kunjungan Web Tinggi",
]

SEGMENT_SHORT = {
    "VIP Tanpa Anak": "VIP Tanpa Anak",
    "Keluarga Mapan Omnichannel": "Keluarga Mapan",
    "Keluarga Besar Pemburu Diskon": "Keluarga Besar",
    "Pembeli Hemat Kunjungan Web Tinggi": "Pembeli Hemat",
}

SEGMENT_COLORS = {
    "VIP Tanpa Anak": "#183D8F",
    "Keluarga Mapan Omnichannel": "#0284C7",
    "Keluarga Besar Pemburu Diskon": "#D97706",
    "Pembeli Hemat Kunjungan Web Tinggi": "#64748B",
}

EDU_ORDER = ["PhD", "Master", "Graduation", "2n Cycle", "Basic"]
AGE_ORDER = ["18-30", "31-45", "46-60", ">60"]
MARITAL_ORDER = ["Berpasangan", "Lajang", "Pernah Menikah", "Lainnya/Tidak Valid"]


def fmt_int(val: float | int | None) -> str:
    if val is None or pd.isna(val):
        return "-"
    return f"{int(round(float(val))):,}".replace(",", ".")


def fmt_signed_int(val: float | int | None) -> str:
    if val is None or pd.isna(val):
        return "-"
    rounded = int(round(float(val)))
    sign = "+" if rounded > 0 else ""
    return f"{sign}{rounded:,}".replace(",", ".")


def fmt_dec(val: float | None, digits: int = 2) -> str:
    if val is None or pd.isna(val):
        return "-"
    s = f"{float(val):,.{digits}f}"
    return s.replace(",", "_").replace(".", ",").replace("_", ".")


def fmt_pct(val: float | None, digits: int = 2) -> str:
    if val is None or pd.isna(val):
        return "-"
    return f"{fmt_dec(val, digits)}%"


def inject_global_styles() -> None:
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

        html, body, [class*="css"], .stApp {
            font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
            background-color: #EEF2F9;
            color: #0F172A;
            overflow-x: hidden;
        }

        [data-testid="stAppViewContainer"], .main {
            overflow-x: hidden;
            max-width: 100%;
        }

        [data-testid="stHeader"] {
            background: transparent;
            height: 2.2rem;
        }

        .block-container {
            padding-top: 1.1rem !important;
            padding-bottom: 2rem !important;
            padding-left: 1.5rem !important;
            padding-right: 1.5rem !important;
            max-width: 1440px;
        }

        /* Header Action Buttons matching Reference Image */
        div[data-testid="stDownloadButton"] > button {
            background-color: #E0E5FA !important;
            color: #2B257A !important;
            border: 1px solid #C7D0F5 !important;
            border-radius: 8px !important;
            min-height: 44px !important;
            font-weight: 600 !important;
            font-size: 0.9rem !important;
            transition: background-color 0.15s ease, border-color 0.15s ease;
        }
        div[data-testid="stDownloadButton"] > button:hover {
            background-color: #CFD7F6 !important;
            border-color: #A5B4FC !important;
            color: #1E1B5E !important;
        }

        div[data-testid="stButton"] > button[kind="primary"] {
            background-color: #4F2D9F !important;
            color: #FFFFFF !important;
            border: 1px solid #4F2D9F !important;
            border-radius: 8px !important;
            min-height: 44px !important;
            font-weight: 600 !important;
            font-size: 0.9rem !important;
        }
        div[data-testid="stButton"] > button[kind="primary"]:hover {
            background-color: #3E2082 !important;
            border-color: #3E2082 !important;
        }

        /* Filter Controls */
        div[data-testid="stSelectbox"] label,
        div[data-testid="stDateInput"] label {
            font-size: 0.76rem !important;
            font-weight: 600 !important;
            color: #475569 !important;
            margin-bottom: 0.25rem !important;
        }

        div[data-testid="stSelectbox"] div[data-baseweb="select"] > div,
        div[data-testid="stDateInput"] div[data-baseweb="input"] {
            background-color: #FFFFFF !important;
            border: 1px solid #CBD5E1 !important;
            border-radius: 8px !important;
            min-height: 44px !important;
        }

        div[data-testid="stSelectbox"] div[data-baseweb="select"] > div:focus-within,
        div[data-testid="stDateInput"] div[data-baseweb="input"]:focus-within {
            border-color: #183D8F !important;
            box-shadow: 0 0 0 2px rgba(24, 61, 143, 0.2) !important;
        }

        div[data-testid="stPopover"] > button {
            background-color: #FFFFFF !important;
            color: #1E293B !important;
            border: 1px solid #CBD5E1 !important;
            border-radius: 8px !important;
            min-height: 44px !important;
            font-weight: 600 !important;
            font-size: 0.875rem !important;
            margin-top: 1.55rem !important;
        }
        div[data-testid="stPopover"] > button:hover {
            border-color: #183D8F !important;
            background-color: #F8FAFC !important;
        }

        /* Bordered chart cards */
        div[data-testid="stVerticalBlockBorderWrapper"] {
            background-color: #FFFFFF !important;
            border: 1px solid #E2E8F0 !important;
            border-radius: 12px !important;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04) !important;
            padding: 0.25rem 0.4rem !important;
        }

        /* Tabs styling */
        div[data-testid="stTabs"] [data-baseweb="tab-list"] {
            gap: 8px;
            border-bottom: 1px solid #CBD5E1;
            margin-top: 0.35rem;
            margin-bottom: 0.85rem;
        }
        div[data-testid="stTabs"] button[data-baseweb="tab"] {
            background: transparent;
            color: #475569;
            font-weight: 600;
            font-size: 0.92rem;
            padding: 0.55rem 0.95rem;
            min-height: 44px;
            border-radius: 8px 8px 0 0;
        }
        div[data-testid="stTabs"] button[data-baseweb="tab"][aria-selected="true"] {
            color: #183D8F !important;
            background-color: #FFFFFF;
            border-bottom: 3px solid #183D8F !important;
        }

        .card-header {
            font-size: 0.96rem;
            font-weight: 700;
            color: #0F172A;
            margin: 0 0 2px 0;
            line-height: 1.3;
        }
        .card-sub {
            font-size: 0.78rem;
            color: #475569;
            margin: 0 0 8px 0;
            line-height: 1.35;
        }
        .insight-badge {
            display: inline-block;
            background: #EFF6FF;
            color: #1E3A8A;
            border: 1px solid #BFDBFE;
            border-radius: 6px;
            padding: 2px 8px;
            font-size: 0.72rem;
            font-weight: 700;
            letter-spacing: 0.02em;
            margin-bottom: 6px;
        }
        .insight-title {
            font-size: 1rem;
            font-weight: 700;
            color: #0F172A;
            margin: 0 0 6px 0;
        }
        .insight-body {
            font-size: 0.86rem;
            color: #1E293B;
            line-height: 1.5;
            margin: 0 0 6px 0;
        }
        .insight-note {
            font-size: 0.78rem;
            color: #475569;
            line-height: 1.45;
            margin: 0;
        }

        @media (max-width: 768px) {
            .block-container {
                padding-left: 0.75rem !important;
                padding-right: 0.75rem !important;
            }
            div[data-testid="stPopover"] > button {
                margin-top: 0 !important;
            }
            div[data-testid="stTabs"] [data-baseweb="tab-list"] {
                flex-wrap: wrap !important;
                gap: 4px !important;
            }
            div[data-testid="stTabs"] button[data-baseweb="tab"] {
                font-size: 0.82rem !important;
                padding: 0.45rem 0.65rem !important;
                white-space: normal !important;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


@st.cache_data(show_spinner="Memuat dataset analitik pelanggan...")
def load_data() -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    if not DATA_CSV.exists():
        raise FileNotFoundError(f"File dataset tidak ditemukan: {DATA_CSV}")
    if not CLEANING_LOG_CSV.exists():
        raise FileNotFoundError(f"File log pembersihan tidak ditemukan: {CLEANING_LOG_CSV}")
    if not METRICS_JSON.exists():
        raise FileNotFoundError(f"File ringkasan metrik tidak ditemukan: {METRICS_JSON}")

    df = pd.read_csv(DATA_CSV)
    df["Dt_Customer_dt"] = pd.to_datetime(df["Dt_Customer"], errors="coerce")
    df["YM"] = df["Dt_Customer_dt"].dt.to_period("M").astype(str)

    cleaning_log = pd.read_csv(CLEANING_LOG_CSV)
    with open(METRICS_JSON, "r", encoding="utf-8") as f:
        metrics = json.load(f)

    return df, cleaning_log, metrics


def init_filter_state() -> None:
    defaults: dict[str, Any] = {
        "f_date": (MIN_DATE, MAX_DATE),
        "f_segment": "Semua Segmen",
        "f_edu": "Semua Pendidikan",
        "f_child": "Semua Status Anak",
        "f_age": "Semua Usia",
        "f_marital": "Semua Status",
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def reset_all_filters() -> None:
    st.session_state["f_date"] = (MIN_DATE, MAX_DATE)
    st.session_state["f_segment"] = "Semua Segmen"
    st.session_state["f_edu"] = "Semua Pendidikan"
    st.session_state["f_child"] = "Semua Status Anak"
    st.session_state["f_age"] = "Semua Usia"
    st.session_state["f_marital"] = "Semua Status"


def render_top_header(n_filtered: int, n_total: int, csv_bytes: bytes) -> None:
    col_banner, col_dl, col_reset = st.columns([6.8, 1.6, 1.6], gap="small", vertical_alignment="center")

    if n_filtered == n_total:
        subtitle = f"PT SANTAPAN NUSANTARA RETAIL · ANALISIS 4P & SEGMENTASI (n = {fmt_int(n_total)})"
    else:
        subtitle = f"PT SANTAPAN NUSANTARA RETAIL · MENAMPILKAN {fmt_int(n_filtered)} DARI {fmt_int(n_total)} PELANGGAN"

    banner_html = f"""
    <div style="
        background: linear-gradient(95deg, #123278 0%, #1C4BA6 100%);
        border-radius: 12px 12px 44px 12px;
        padding: 13px 22px;
        display: flex;
        align-items: center;
        gap: 14px;
        box-shadow: 0 3px 10px rgba(18, 50, 120, 0.16);
        min-height: 66px;
    ">
        <div style="
            width: 40px;
            height: 40px;
            border-radius: 10px;
            background: #FFFFFF;
            display: flex;
            align-items: flex-end;
            justify-content: center;
            gap: 3.5px;
            padding: 8px 7px;
            box-sizing: border-box;
            flex-shrink: 0;
        " aria-hidden="true">
            <span style="display:block; width:5px; height:10px; border-radius:1.5px; background:#123278;"></span>
            <span style="display:block; width:5px; height:16px; border-radius:1.5px; background:#1C4BA6;"></span>
            <span style="display:block; width:5px; height:22px; border-radius:1.5px; background:#0284C7;"></span>
        </div>
        <div style="min-width: 0;">
            <div style="
                color: #FFFFFF;
                font-size: 20px;
                font-weight: 800;
                line-height: 1.2;
                letter-spacing: -0.01em;
            ">Dashboard Pemasaran Pelanggan</div>
            <div style="
                color: #DBEAFE;
                font-size: 11px;
                font-weight: 600;
                letter-spacing: 0.04em;
                margin-top: 3px;
            ">{subtitle}</div>
        </div>
    </div>
    """
    with col_banner:
        st.html(banner_html)

    with col_dl:
        st.download_button(
            label="Unduh CSV",
            data=csv_bytes,
            file_name="santapan_nusantara_terfilter.csv",
            mime="text/csv",
            width="stretch",
            help="Unduh data pelanggan sesuai filter aktif saat ini",
        )

    with col_reset:
        st.button(
            label="Reset Filter",
            type="primary",
            on_click=reset_all_filters,
            width="stretch",
            help="Kembalikan seluruh filter ke kondisi awal (2.228 pelanggan)",
        )


def render_kpi_strip(df_f: pd.DataFrame, df_all: pd.DataFrame) -> None:
    n_cust = len(df_f)
    n_all = len(df_all)
    cust_share = (n_cust / n_all * 100.0) if n_all else 0.0

    total_spending = float(df_f["Total_Spending"].sum())
    all_spending = float(df_all["Total_Spending"].sum())
    spend_share = (total_spending / all_spending * 100.0) if all_spending else 0.0
    median_spend = float(df_f["Total_Spending"].median())

    inc_asli = df_f["Income_Asli"].dropna()
    n_inc_asli = len(inc_asli)
    median_inc = float(inc_asli.median()) if n_inc_asli > 0 else None
    base_median_inc = float(df_all["Income_Asli"].dropna().median())
    if median_inc is not None and n_cust < n_all and base_median_inc > 0:
        diff_inc_pct = (median_inc - base_median_inc) / base_median_inc * 100.0
        sign_inc = "+" if diff_inc_pct > 0 else ""
        inc_sub = f"n = {fmt_int(n_inc_asli)} asli ({sign_inc}{fmt_dec(diff_inc_pct, 1)}% vs basis)"
    else:
        inc_sub = f"n = {fmt_int(n_inc_asli)} data asli"

    resp_count = int(df_f["Response"].sum())
    resp_rate = (resp_count / n_cust * 100.0) if n_cust > 0 else 0.0

    cost_u = n_cust * 3
    rev_u = resp_count * 11
    net_u = rev_u - cost_u
    net_status = "Surplus" if net_u >= 0 else "Defisit"

    total_purchases = int(df_f["Total_Purchases"].sum())
    aov = (total_spending / total_purchases) if total_purchases > 0 else 0.0

    kpi_html = f"""
    <style>
        .kpi-strip {{
            display: grid;
            grid-template-columns: repeat(6, minmax(0, 1fr));
            gap: 12px;
            margin: 8px 0 10px 0;
            font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
        }}
        .kpi-box {{
            border-radius: 10px;
            padding: 13px 15px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            min-height: 98px;
            box-shadow: 0 2px 6px rgba(15, 23, 42, 0.06);
            font-variant-numeric: tabular-nums;
        }}
        .kpi-label {{
            font-size: 12px;
            font-weight: 600;
            line-height: 1.25;
            margin-bottom: 4px;
        }}
        .kpi-val {{
            font-size: 26px;
            font-weight: 800;
            line-height: 1.15;
            letter-spacing: -0.02em;
            margin: 2px 0 6px 0;
        }}
        .kpi-sub {{
            font-size: 11px;
            font-weight: 600;
            line-height: 1.3;
        }}
        @media (max-width: 1100px) {{
            .kpi-strip {{ grid-template-columns: repeat(3, minmax(0, 1fr)); }}
        }}
        @media (max-width: 640px) {{
            .kpi-strip {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
            .kpi-val {{ font-size: 22px; }}
        }}
    </style>
    <div class="kpi-strip">
        <div class="kpi-box" style="background:#FFFFFF; border:1.5px solid #9366CC; color:#0F172A;">
            <div class="kpi-label" style="color:#334155;">Total Belanja (2 Thn)</div>
            <div class="kpi-val" style="color:#0F172A;">{fmt_int(total_spending)}</div>
            <div class="kpi-sub" style="color:#15803D;">{fmt_dec(spend_share, 1)}% dari basis &middot; Median {fmt_int(median_spend)}</div>
        </div>
        <div class="kpi-box" style="background:linear-gradient(135deg, #0A4D96 0%, #0E66C2 100%); color:#FFFFFF;">
            <div class="kpi-label" style="color:#E0F2FE;">Pelanggan Analitik</div>
            <div class="kpi-val">{fmt_int(n_cust)}</div>
            <div class="kpi-sub" style="color:#E0F2FE;">{fmt_dec(cust_share, 1)}% dari {fmt_int(n_all)} total</div>
        </div>
        <div class="kpi-box" style="background:linear-gradient(135deg, #036094 0%, #0273B2 100%); color:#FFFFFF;">
            <div class="kpi-label" style="color:#E0F2FE;">Median Pendapatan</div>
            <div class="kpi-val">{fmt_int(median_inc)}</div>
            <div class="kpi-sub" style="color:#E0F2FE;">{inc_sub}</div>
        </div>
        <div class="kpi-box" style="background:linear-gradient(135deg, #047857 0%, #05855E 100%); color:#FFFFFF;">
            <div class="kpi-label" style="color:#DCFCE7;">Respons Kampanye</div>
            <div class="kpi-val">{fmt_pct(resp_rate, 2)}</div>
            <div class="kpi-sub" style="color:#DCFCE7;">{fmt_int(resp_count)} penerima (Impas 27,27%)</div>
        </div>
        <div class="kpi-box" style="background:linear-gradient(135deg, #BE123C 0%, #D12F56 100%); color:#FFFFFF;">
            <div class="kpi-label" style="color:#FFE4E6;">Selisih Bersih Kampanye</div>
            <div class="kpi-val">{fmt_signed_int(net_u)}</div>
            <div class="kpi-sub" style="color:#FFE4E6;">{net_status} &middot; Biaya {fmt_int(cost_u)} vs Hasil {fmt_int(rev_u)}</div>
        </div>
        <div class="kpi-box" style="background:linear-gradient(135deg, #6D28D9 0%, #7E3AF2 100%); color:#FFFFFF;">
            <div class="kpi-label" style="color:#EDE9FE;">Nilai Order (AOV)</div>
            <div class="kpi-val">{fmt_dec(aov, 2)}</div>
            <div class="kpi-sub" style="color:#EDE9FE;">{fmt_int(total_purchases)} transaksi (3 kanal)</div>
        </div>
    </div>
    """
    st.html(kpi_html)


def render_funnel_svg(n_cust: int, n_any_cmp: int, n_resp: int) -> None:
    any_rate = (n_any_cmp / n_cust * 100.0) if n_cust > 0 else 0.0
    last_from_any = (n_resp / n_any_cmp * 100.0) if n_any_cmp > 0 else 0.0
    overall_rate = (n_resp / n_cust * 100.0) if n_cust > 0 else 0.0

    funnel_doc = f"""<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="utf-8" />
<style>
  @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@600;700;800&display=swap');
  html, body {{
    margin: 0;
    padding: 0;
    background: transparent;
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    overflow: hidden;
  }}
  .wrap {{
    width: 100%;
    display: flex;
    flex-direction: column;
    align-items: center;
  }}
  svg {{
    width: 100%;
    max-width: 380px;
    height: auto;
    display: block;
  }}
  .caption {{
    font-size: 12px;
    color: #475569;
    margin-top: 4px;
    text-align: center;
    line-height: 1.35;
  }}
</style>
</head>
<body>
  <div class="wrap">
    <svg viewBox="0 0 390 268" role="img" aria-label="Funnel konversi kampanye pelanggan">
      <!-- Tier 1: Pelanggan Analitik -->
      <polygon points="18,10 182,10 164,70 36,70" fill="#4F5BD5"/>
      <polygon points="36,70 164,70 152,82 48,82" fill="#2B368C"/>
      <text x="100" y="47" text-anchor="middle" fill="#FFFFFF" font-size="20" font-weight="800">{fmt_int(n_cust)}</text>

      <!-- Connector 1 -->
      <line x1="173" y1="40" x2="232" y2="40" stroke="#4F5BD5" stroke-width="1.8"/>
      <circle cx="235" cy="40" r="3.5" fill="#FFFFFF" stroke="#4F5BD5" stroke-width="2"/>
      <text x="245" y="44" fill="#1E293B" font-size="12.5" font-weight="600">Pelanggan Analitik</text>

      <!-- Conversion 1->2 -->
      <text x="195" y="88" text-anchor="middle" fill="#1E40AF" font-size="13" font-weight="800">{fmt_dec(any_rate, 1)}%</text>

      <!-- Tier 2: Pernah Terima Kampanye -->
      <polygon points="40,94 160,94 144,154 56,154" fill="#0B63B8"/>
      <polygon points="56,154 144,154 134,166 66,166" fill="#063B70"/>
      <text x="100" y="131" text-anchor="middle" fill="#FFFFFF" font-size="20" font-weight="800">{fmt_int(n_any_cmp)}</text>

      <!-- Connector 2 -->
      <line x1="152" y1="124" x2="232" y2="124" stroke="#0B63B8" stroke-width="1.8"/>
      <circle cx="235" cy="124" r="3.5" fill="#FFFFFF" stroke="#0B63B8" stroke-width="2"/>
      <text x="245" y="121" fill="#1E293B" font-size="12.5" font-weight="600">Pernah Terima</text>
      <text x="245" y="137" fill="#1E293B" font-size="12.5" font-weight="600">Kampanye</text>

      <!-- Conversion 2->3 -->
      <text x="195" y="172" text-anchor="middle" fill="#0369A1" font-size="13" font-weight="800">{fmt_dec(last_from_any, 1)}%</text>

      <!-- Tier 3: Respons Kampanye Terakhir + Arrow Base -->
      <polygon points="58,178 142,178 130,232 70,232" fill="#0284C7"/>
      <polygon points="58,232 142,232 100,260" fill="#0369A1"/>
      <text x="100" y="213" text-anchor="middle" fill="#FFFFFF" font-size="20" font-weight="800">{fmt_int(n_resp)}</text>

      <!-- Connector 3 -->
      <line x1="136" y1="205" x2="232" y2="205" stroke="#0284C7" stroke-width="1.8"/>
      <circle cx="235" cy="205" r="3.5" fill="#FFFFFF" stroke="#0284C7" stroke-width="2"/>
      <text x="245" y="202" fill="#1E293B" font-size="12.5" font-weight="600">Respons Kampanye</text>
      <text x="245" y="218" fill="#1E293B" font-size="12.5" font-weight="600">Terakhir</text>
    </svg>
    <div class="caption">
      Konversi keseluruhan ke kampanye terakhir: <strong style="color:#0F172A;">{fmt_pct(overall_rate, 2)}</strong> (ambang impas 27,27%).
    </div>
  </div>
</body>
</html>"""
    components.html(funnel_doc, height=295, scrolling=False)


def apply_base_plotly_layout(fig: go.Figure, height: int = 290, margin_t: int = 38) -> go.Figure:
    fig.update_layout(
        height=height,
        margin=dict(l=56, r=44, t=margin_t, b=46),
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(family="Plus Jakarta Sans, Segoe UI, sans-serif", size=11.5, color="#334155"),
        hovermode="x unified",
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.04,
            xanchor="left",
            x=0.0,
            bgcolor="rgba(255,255,255,0)",
            font=dict(size=11, color="#1E293B"),
        ),
    )
    fig.update_xaxes(
        showgrid=False,
        linecolor="#CBD5E1",
        tickfont=dict(size=10.5, color="#475569"),
        automargin=True,
        title_standoff=10,
    )
    fig.update_yaxes(
        gridcolor="#E2E8F0",
        zeroline=False,
        tickfont=dict(size=10.5, color="#475569"),
        automargin=True,
        title_standoff=10,
    )
    return fig


def chart_cohort_trend(df_f: pd.DataFrame) -> go.Figure:
    monthly = (
        df_f.dropna(subset=["Dt_Customer_dt"])
        .groupby("YM", as_index=False)
        .agg(
            pelanggan=("Customer_Key", "count"),
            belanja=("Total_Spending", "sum"),
            respons=("Response", "sum"),
        )
        .sort_values("YM")
    )
    monthly["resp_pct"] = np.where(monthly["pelanggan"] > 0, monthly["respons"] / monthly["pelanggan"] * 100.0, 0.0)
    monthly["label"] = pd.to_datetime(monthly["YM"] + "-01").dt.strftime("%b %y")

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Scatter(
            x=monthly["label"],
            y=monthly["belanja"],
            name="Total Belanja Kohort",
            mode="lines+markers",
            line=dict(color="#E86A33", width=2.2),
            marker=dict(size=5.5, color="#E86A33"),
            fill="tozeroy",
            fillcolor="rgba(232, 106, 51, 0.13)",
            customdata=monthly["pelanggan"],
            hovertemplate="<b>%{x}</b><br>Belanja: %{y:,.0f}<br>Pelanggan baru: %{customdata}<extra></extra>",
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=monthly["label"],
            y=monthly["resp_pct"],
            name="Tingkat Respons (%)",
            mode="lines+markers",
            line=dict(color="#0E9F6E", width=2.2),
            marker=dict(size=5.5, color="#0E9F6E"),
            fill="tozeroy",
            fillcolor="rgba(14, 159, 110, 0.12)",
            customdata=monthly["respons"],
            hovertemplate="<b>%{x}</b><br>Respons: %{y:.2f}% (%{customdata} orang)<extra></extra>",
        ),
        secondary_y=True,
    )

    if len(monthly) >= 3:
        x_idx = np.arange(len(monthly), dtype=float)
        slope, intercept = np.polyfit(x_idx, monthly["resp_pct"].to_numpy(dtype=float), 1)
        fig.add_trace(
            go.Scatter(
                x=monthly["label"],
                y=slope * x_idx + intercept,
                name="Tren Respons",
                mode="lines",
                line=dict(color="#047857", width=1.4, dash="dot"),
                hoverinfo="skip",
            ),
            secondary_y=True,
        )

    apply_base_plotly_layout(fig, height=295, margin_t=42)
    fig.update_xaxes(nticks=12, tickangle=-30, automargin=True)
    fig.update_yaxes(title_text="Belanja", secondary_y=False, title_font=dict(size=11, color="#C2410C"), automargin=True, title_standoff=10)
    fig.update_yaxes(
        title_text="Respons (%)",
        secondary_y=True,
        showgrid=False,
        rangemode="tozero",
        title_font=dict(size=11, color="#047857"),
        automargin=True,
        title_standoff=10,
    )
    return fig


def chart_product_pareto(df_f: pd.DataFrame) -> tuple[go.Figure, float]:
    cat_map = [
        ("Wines", "MntWines"),
        ("Meat", "MntMeatProducts"),
        ("Gold", "MntGoldProds"),
        ("Fish", "MntFishProducts"),
        ("Sweet", "MntSweetProducts"),
        ("Fruits", "MntFruits"),
    ]
    rows = [{"kategori": label, "total": float(df_f[col].sum())} for label, col in cat_map]
    pdf = pd.DataFrame(rows).sort_values("total", ascending=False).reset_index(drop=True)
    grand = pdf["total"].sum()
    pdf["pct"] = np.where(grand > 0, pdf["total"] / grand * 100.0, 0.0)
    pdf["cum_pct"] = pdf["pct"].cumsum()
    top2_share = float(pdf.head(2)["pct"].sum()) if len(pdf) >= 2 else 0.0

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(
            x=pdf["kategori"],
            y=pdf["total"],
            name="Total Belanja",
            marker_color="#C084DC",
            hovertemplate="<b>%{x}</b><br>Belanja: %{y:,.0f}<extra></extra>",
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=pdf["kategori"],
            y=pdf["cum_pct"],
            name="Kumulatif (%)",
            mode="lines+markers",
            line=dict(color="#1D4ED8", width=2.2),
            marker=dict(size=6, color="#1D4ED8"),
            hovertemplate="<b>%{x}</b><br>Pangsa kumulatif: %{y:.1f}%<extra></extra>",
        ),
        secondary_y=True,
    )
    apply_base_plotly_layout(fig, height=265, margin_t=38)
    fig.update_yaxes(title_text="Belanja", secondary_y=False, rangemode="tozero")
    fig.update_yaxes(
        title_text="Kumulatif (%)",
        secondary_y=True,
        showgrid=False,
        range=[0, 108],
    )
    return fig, top2_share


def chart_campaign_combo(df_f: pd.DataFrame) -> go.Figure:
    cmp_cols = [
        ("Cmp 1", "AcceptedCmp1"),
        ("Cmp 2", "AcceptedCmp2"),
        ("Cmp 3", "AcceptedCmp3"),
        ("Cmp 4", "AcceptedCmp4"),
        ("Cmp 5", "AcceptedCmp5"),
        ("Terakhir", "Response"),
    ]
    n_cust = len(df_f)
    rows = []
    for label, col in cmp_cols:
        cnt = int(df_f[col].sum())
        rate = (cnt / n_cust * 100.0) if n_cust > 0 else 0.0
        rows.append({"kampanye": label, "penerima": cnt, "rate": rate})
    cdf = pd.DataFrame(rows)

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(
            x=cdf["kampanye"],
            y=cdf["penerima"],
            name="Jumlah Penerima",
            marker_color="#0B63B8",
            hovertemplate="<b>%{x}</b><br>Penerima: %{y:,.0f} pelanggan<extra></extra>",
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=cdf["kampanye"],
            y=cdf["rate"],
            name="Respons (%)",
            mode="lines+markers",
            line=dict(color="#E05A70", width=2.3),
            marker=dict(size=6, color="#E05A70"),
            hovertemplate="<b>%{x}</b><br>Respons: %{y:.2f}%<extra></extra>",
        ),
        secondary_y=True,
    )
    fig.add_hline(
        y=BREAKEVEN_RATE,
        secondary_y=True,
        line_dash="dash",
        line_color="#D97706",
        line_width=1.6,
    )
    fig.add_annotation(
        x=0.01,
        xref="paper",
        y=BREAKEVEN_RATE,
        yref="y2",
        text="Impas 27,27%",
        showarrow=False,
        xanchor="left",
        yanchor="bottom",
        yshift=3,
        font=dict(size=10.5, color="#B45309"),
        bgcolor="rgba(255,255,255,0.85)",
    )
    apply_base_plotly_layout(fig, height=265, margin_t=38)
    max_rate = max(34.0, float(cdf["rate"].max()) * 1.18) if len(cdf) else 34.0
    fig.update_yaxes(title_text="Penerima", secondary_y=False, rangemode="tozero")
    fig.update_yaxes(
        title_text="Respons (%)",
        secondary_y=True,
        showgrid=False,
        range=[0, max_rate],
    )
    return fig


def chart_segment_combo(df_f: pd.DataFrame) -> go.Figure:
    rows = []
    for seg in SEGMENT_ORDER:
        sub = df_f[df_f["Segment"] == seg]
        if len(sub) == 0:
            continue
        rows.append(
            {
                "segmen": SEGMENT_SHORT[seg],
                "belanja": float(sub["Total_Spending"].sum()),
                "resp_pct": float(sub["Response"].mean() * 100.0),
                "pelanggan": len(sub),
            }
        )
    sdf = pd.DataFrame(rows)

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    if len(sdf) > 0:
        fig.add_trace(
            go.Bar(
                x=sdf["segmen"],
                y=sdf["belanja"],
                name="Total Belanja",
                marker_color="#1FB6CE",
                customdata=sdf["pelanggan"],
                hovertemplate="<b>%{x}</b><br>Belanja: %{y:,.0f}<br>Pelanggan: %{customdata}<extra></extra>",
            ),
            secondary_y=False,
        )
        fig.add_trace(
            go.Scatter(
                x=sdf["segmen"],
                y=sdf["resp_pct"],
                name="Respons Terakhir (%)",
                mode="lines+markers",
                line=dict(color="#6D28D9", width=2.3),
                marker=dict(size=6.5, color="#6D28D9"),
                hovertemplate="<b>%{x}</b><br>Respons terakhir: %{y:.2f}%<extra></extra>",
            ),
            secondary_y=True,
        )
    apply_base_plotly_layout(fig, height=265, margin_t=38)
    max_r = max(36.0, float(sdf["resp_pct"].max()) * 1.2) if len(sdf) > 0 else 36.0
    fig.update_yaxes(title_text="Belanja", secondary_y=False, rangemode="tozero")
    fig.update_yaxes(title_text="Respons (%)", secondary_y=True, showgrid=False, range=[0, max_r])
    return fig


def chart_people_children_edu(df_f: pd.DataFrame) -> go.Figure:
    grp = (
        df_f.groupby(["Education", "Has_Children"], as_index=False)
        .agg(median_spend=("Total_Spending", "median"), n=("Customer_Key", "count"))
    )
    fig = go.Figure()
    for status, color in [("Tidak Punya Anak", "#183D8F"), ("Punya Anak", "#0EA5E9")]:
        sub = grp[grp["Has_Children"] == status].copy()
        sub["Education"] = pd.Categorical(sub["Education"], categories=EDU_ORDER, ordered=True)
        sub = sub.sort_values("Education")
        if len(sub) == 0:
            continue
        fig.add_trace(
            go.Bar(
                x=sub["Education"].astype(str),
                y=sub["median_spend"],
                name=status,
                marker_color=color,
                customdata=sub["n"],
                hovertemplate="<b>%{x}</b> (" + status + ")<br>Median belanja: %{y:,.0f}<br>n = %{customdata}<extra></extra>",
            )
        )
    fig.update_layout(barmode="group", hovermode="x unified")
    apply_base_plotly_layout(fig, height=320, margin_t=40)
    fig.update_yaxes(title_text="Median Belanja (2 Thn)", rangemode="tozero")
    return fig


def chart_channel_by_segment(df_f: pd.DataFrame) -> go.Figure:
    rows = []
    for seg in SEGMENT_ORDER:
        sub = df_f[df_f["Segment"] == seg]
        if len(sub) == 0:
            continue
        rows.append(
            {
                "segmen": SEGMENT_SHORT[seg],
                "Toko Fisik": int(sub["NumStorePurchases"].sum()),
                "Situs Web": int(sub["NumWebPurchases"].sum()),
                "Katalog": int(sub["NumCatalogPurchases"].sum()),
            }
        )
    cdf = pd.DataFrame(rows)
    fig = go.Figure()
    if len(cdf) > 0:
        for kanal, color in [("Toko Fisik", "#183D8F"), ("Situs Web", "#1FB6CE"), ("Katalog", "#6D28D9")]:
            fig.add_trace(
                go.Bar(
                    x=cdf["segmen"],
                    y=cdf[kanal],
                    name=kanal,
                    marker_color=color,
                    hovertemplate="<b>%{x}</b><br>" + kanal + ": %{y:,.0f} transaksi<extra></extra>",
                )
            )
    fig.update_layout(barmode="stack", hovermode="x unified")
    apply_base_plotly_layout(fig, height=320, margin_t=40)
    fig.update_yaxes(title_text="Total Transaksi", rangemode="tozero")
    return fig


def chart_income_vs_spending(df_f: pd.DataFrame) -> go.Figure:
    sub = df_f.dropna(subset=["Income_Asli"]).copy()
    fig = go.Figure()
    for seg in SEGMENT_ORDER:
        s = sub[sub["Segment"] == seg]
        if len(s) == 0:
            continue
        fig.add_trace(
            go.Scatter(
                x=s["Income_Asli"],
                y=s["Total_Spending"],
                name=SEGMENT_SHORT[seg],
                mode="markers",
                marker=dict(size=6.5, opacity=0.72, color=SEGMENT_COLORS[seg]),
                customdata=np.stack(
                    [
                        s["Customer_Key"],
                        s["Education"],
                        s["Age"],
                        s["Total_Children"],
                        s["Dominant_Product"],
                        s["Response"],
                    ],
                    axis=-1,
                ),
                hovertemplate=(
                    "<b>Key %{customdata[0]}</b> (" + SEGMENT_SHORT[seg] + ")<br>"
                    "Pendapatan: %{x:,.0f} | Belanja: %{y:,.0f}<br>"
                    "Pendidikan: %{customdata[1]} | Usia: %{customdata[2]} | Anak: %{customdata[3]}<br>"
                    "Produk utama: %{customdata[4]} | Response: %{customdata[5]}<extra></extra>"
                ),
            )
        )
    apply_base_plotly_layout(fig, height=360, margin_t=42)
    fig.update_layout(hovermode="closest")
    fig.update_xaxes(title_text="Pendapatan Tahunan Asli (tanpa imputasi)")
    fig.update_yaxes(title_text="Total Belanja (2 Tahun)", rangemode="tozero")
    return fig


def chart_simpson_scatter(df_f: pd.DataFrame, color_mode: str) -> go.Figure:
    fig = go.Figure()
    if color_mode == "Warna menurut Segmen":
        groups = [(seg, SEGMENT_SHORT[seg], SEGMENT_COLORS[seg], df_f[df_f["Segment"] == seg]) for seg in SEGMENT_ORDER]
    else:
        groups = [
            ("Tidak Punya Anak", "Tidak Punya Anak", "#183D8F", df_f[df_f["Has_Children"] == "Tidak Punya Anak"]),
            ("Punya Anak", "Punya Anak", "#E86A33", df_f[df_f["Has_Children"] == "Punya Anak"]),
        ]

    rng = np.random.default_rng(42)
    for _, label, color, sub in groups:
        if len(sub) == 0:
            continue
        jitter_x = sub["NumWebVisitsMonth"].to_numpy(dtype=float) + rng.uniform(-0.18, 0.18, size=len(sub))
        fig.add_trace(
            go.Scatter(
                x=jitter_x,
                y=sub["Total_Spending"],
                name=label,
                mode="markers",
                marker=dict(size=6, opacity=0.68, color=color),
                customdata=np.stack(
                    [sub["NumWebVisitsMonth"], sub["Income_Asli"].fillna(-1), sub["Total_Children"], sub["Segment"]],
                    axis=-1,
                ),
                hovertemplate=(
                    "<b>%{customdata[3]}</b><br>"
                    "Kunjungan Web/Bln: %{customdata[0]}<br>"
                    "Total Belanja: %{y:,.0f}<br>"
                    "Anak: %{customdata[2]}<extra></extra>"
                ),
            )
        )

    apply_base_plotly_layout(fig, height=350, margin_t=40)
    fig.update_layout(hovermode="closest")
    fig.update_xaxes(title_text="Kunjungan Situs Web per Bulan (NumWebVisitsMonth, dengan jitter tipis)")
    fig.update_yaxes(title_text="Total Belanja (2 Tahun)", rangemode="tozero")
    return fig


def build_segment_summary_table(df_f: pd.DataFrame) -> pd.DataFrame:
    total_cust = len(df_f)
    total_spend = float(df_f["Total_Spending"].sum())
    rows = []
    for seg in SEGMENT_ORDER:
        sub = df_f[df_f["Segment"] == seg]
        if len(sub) == 0:
            continue
        n = len(sub)
        sp = float(sub["Total_Spending"].sum())
        inc_asli = sub["Income_Asli"].dropna()
        med_inc = float(inc_asli.median()) if len(inc_asli) > 0 else np.nan
        resp_pct = float(sub["Response"].mean() * 100.0)
        rows.append(
            {
                "Segmen": seg,
                "Pelanggan": n,
                "Pelanggan (%)": round(n / total_cust * 100.0, 2) if total_cust else 0.0,
                "Median Pendapatan": round(med_inc, 0) if not np.isnan(med_inc) else None,
                "Total Belanja": round(sp, 0),
                "Belanja (%)": round(sp / total_spend * 100.0, 2) if total_spend else 0.0,
                "Median Belanja": round(float(sub["Total_Spending"].median()), 0),
                "Web Visits/Bln": round(float(sub["NumWebVisitsMonth"].mean()), 2),
                "Respons (%)": round(resp_pct, 2),
                "Status Impas": "Surplus" if resp_pct >= BREAKEVEN_RATE else "Defisit",
            }
        )
    return pd.DataFrame(rows)


def main() -> None:
    inject_global_styles()
    init_filter_state()

    try:
        df, cleaning_log, metrics = load_data()
    except FileNotFoundError as exc:
        st.error(f"Gagal memuat data dashboard: {exc}. Pastikan folder data/ tersedia lengkap.")
        st.stop()
    except Exception as exc:
        st.error(f"Terjadi kesalahan saat membaca dataset: {exc}")
        st.stop()

    # Apply active filters BEFORE rendering header so count & CSV reflect live selection
    date_val = st.session_state["f_date"]
    if isinstance(date_val, (tuple, list)) and len(date_val) == 2:
        start_d, end_d = date_val[0], date_val[1]
    elif isinstance(date_val, (tuple, list)) and len(date_val) == 1:
        start_d, end_d = date_val[0], MAX_DATE
    else:
        start_d, end_d = MIN_DATE, MAX_DATE

    mask = (df["Dt_Customer_dt"].dt.date >= start_d) & (df["Dt_Customer_dt"].dt.date <= end_d)
    if st.session_state["f_segment"] != "Semua Segmen":
        mask &= df["Segment"] == st.session_state["f_segment"]
    if st.session_state["f_edu"] != "Semua Pendidikan":
        mask &= df["Education"] == st.session_state["f_edu"]
    if st.session_state["f_child"] != "Semua Status Anak":
        mask &= df["Has_Children"] == st.session_state["f_child"]
    if st.session_state["f_age"] != "Semua Usia":
        mask &= df["Age_Group"] == st.session_state["f_age"]
    if st.session_state["f_marital"] != "Semua Status":
        mask &= df["Marital_Group"] == st.session_state["f_marital"]

    df_f = df.loc[mask].copy()
    export_df = df_f.drop(columns=["Dt_Customer_dt", "YM"], errors="ignore")
    csv_bytes = export_df.to_csv(index=False).encode("utf-8")

    render_top_header(n_filtered=len(df_f), n_total=len(df), csv_bytes=csv_bytes)

    # 4-Box Horizontal Filter Bar + Advanced Popover
    c_date, c_seg, c_edu, c_child, c_adv = st.columns([2.5, 2.5, 2.0, 2.0, 1.3], gap="small")
    with c_date:
        st.date_input(
            "Periode Pendaftaran",
            min_value=MIN_DATE,
            max_value=MAX_DATE,
            format="YYYY-MM-DD",
            key="f_date",
        )
    with c_seg:
        st.selectbox(
            "Segmen Pelanggan",
            ["Semua Segmen"] + SEGMENT_ORDER,
            key="f_segment",
        )
    with c_edu:
        st.selectbox(
            "Tingkat Pendidikan",
            ["Semua Pendidikan"] + EDU_ORDER,
            key="f_edu",
        )
    with c_child:
        st.selectbox(
            "Status Anak",
            ["Semua Status Anak", "Tidak Punya Anak", "Punya Anak"],
            key="f_child",
        )
    with c_adv:
        with st.popover("Usia & Status", width="stretch"):
            st.selectbox("Kelompok Usia (2014)", ["Semua Usia"] + AGE_ORDER, key="f_age")
            st.selectbox("Status Pernikahan", ["Semua Status"] + MARITAL_ORDER, key="f_marital")

    # Empty State handling (R-27)
    if len(df_f) == 0:
        with st.container(border=True):
            st.markdown("#### Tidak ada pelanggan yang sesuai kombinasi filter saat ini")
            st.write(
                f"Filter aktif: Periode `{start_d}` s.d. `{end_d}`, "
                f"Segmen `{st.session_state['f_segment']}`, Pendidikan `{st.session_state['f_edu']}`, "
                f"Status Anak `{st.session_state['f_child']}`, Usia `{st.session_state['f_age']}`, "
                f"Status Pernikahan `{st.session_state['f_marital']}`."
            )
            st.button(
                "Reset Semua Filter",
                type="primary",
                on_click=reset_all_filters,
                key="empty_reset_btn",
            )
        st.stop()

    # 6 Color-Coded KPI Strip
    render_kpi_strip(df_f=df_f, df_all=df)

    # 3 Navigation Tabs
    tab_exec, tab_4p, tab_conf = st.tabs(
        [
            "Ringkasan Eksekutif 4P",
            "Analisis 4P & Segmentasi",
            "Korelasi, Confounder & Audit Data",
        ]
    )

    with tab_exec:
        col_funnel, col_trend = st.columns([1.05, 1.95], gap="medium")
        with col_funnel:
            with st.container(border=True):
                st.markdown('<p class="card-header">Funnel Konversi Kampanye</p>', unsafe_allow_html=True)
                st.markdown(
                    '<p class="card-sub">Alur dari basis pelanggan ke penerimaan kampanye apa pun hingga kampanye terakhir</p>',
                    unsafe_allow_html=True,
                )
                n_any = int((df_f["Total_Accepted_All"] > 0).sum())
                n_resp = int(df_f["Response"].sum())
                render_funnel_svg(n_cust=len(df_f), n_any_cmp=n_any, n_resp=n_resp)

        with col_trend:
            with st.container(border=True):
                st.markdown(
                    '<p class="card-header">Tren Kohort Pendaftaran: Total Belanja & Respons Kampanye</p>',
                    unsafe_allow_html=True,
                )
                st.markdown(
                    '<p class="card-sub">Agregasi bulanan menurut tanggal daftar (Dt_Customer); pelanggan lama cenderung lebih responsif</p>',
                    unsafe_allow_html=True,
                )
                st.plotly_chart(chart_cohort_trend(df_f), width="stretch", theme=None, config={"displayModeBar": False})

        col_b1, col_b2, col_b3 = st.columns(3, gap="medium")
        with col_b1:
            with st.container(border=True):
                fig_prod, top2_share = chart_product_pareto(df_f)
                st.markdown('<p class="card-header">Product: Belanja & Pareto per Kategori</p>', unsafe_allow_html=True)
                st.markdown(
                    f'<p class="card-sub">Wines + Meat menyumbang <strong>{fmt_pct(top2_share, 1)}</strong> dari total belanja pilihan</p>',
                    unsafe_allow_html=True,
                )
                st.plotly_chart(fig_prod, width="stretch", theme=None, config={"displayModeBar": False})

        with col_b2:
            with st.container(border=True):
                st.markdown('<p class="card-header">Promotion: Penerima & Respons 6 Kampanye</p>', unsafe_allow_html=True)
                st.markdown(
                    '<p class="card-sub">Perbandingan rasio respons tiap kampanye terhadap ambang impas 27,27%</p>',
                    unsafe_allow_html=True,
                )
                st.plotly_chart(chart_campaign_combo(df_f), width="stretch", theme=None, config={"displayModeBar": False})

        with col_b3:
            with st.container(border=True):
                st.markdown('<p class="card-header">Segmen K-Means: Belanja & Respons (%)</p>', unsafe_allow_html=True)
                st.markdown(
                    '<p class="card-sub">Kontribusi belanja kumulatif vs tingkat respons kampanye terakhir per segmen</p>',
                    unsafe_allow_html=True,
                )
                st.plotly_chart(chart_segment_combo(df_f), width="stretch", theme=None, config={"displayModeBar": False})

    with tab_4p:
        r1_left, r1_right = st.columns(2, gap="medium")
        with r1_left:
            with st.container(border=True):
                st.markdown(
                    '<p class="card-header">PB1 (People): Median Belanja menurut Status Anak & Pendidikan</p>',
                    unsafe_allow_html=True,
                )
                st.markdown(
                    '<p class="card-sub">Median dipakai karena distribusi belanja menceng ke kanan (skewness = 0,86)</p>',
                    unsafe_allow_html=True,
                )
                st.plotly_chart(chart_people_children_edu(df_f), width="stretch", theme=None, config={"displayModeBar": False})

        with r1_right:
            with st.container(border=True):
                st.markdown(
                    '<p class="card-header">PB4 (Place): Volume Transaksi per Kanal menurut Segmen</p>',
                    unsafe_allow_html=True,
                )
                st.markdown(
                    '<p class="card-sub">Toko unggul volume (46,2%), namun regresi OLS menunjukkan Katalog bernilai +69,31 per transaksi</p>',
                    unsafe_allow_html=True,
                )
                st.plotly_chart(chart_channel_by_segment(df_f), width="stretch", theme=None, config={"displayModeBar": False})

        with st.container(border=True):
            st.markdown(
                '<p class="card-header">PB1 x PB2: Pendapatan Tahunan (Asli) vs Total Belanja menurut Segmen</p>',
                unsafe_allow_html=True,
            )
            st.markdown(
                '<p class="card-sub">Hanya menampilkan baris dengan Income_Asli non-imputasi untuk menghindari bias imputasi</p>',
                unsafe_allow_html=True,
            )
            st.plotly_chart(chart_income_vs_spending(df_f), width="stretch", theme=None, config={"displayModeBar": False})

        with st.container(border=True):
            st.markdown(
                '<p class="card-header">Tabel Profil Segmen K-Means (Dinamis sesuai Filter)</p>',
                unsafe_allow_html=True,
            )
            seg_tbl = build_segment_summary_table(df_f)
            st.dataframe(
                seg_tbl,
                width="stretch",
                hide_index=True,
                column_config={
                    "Pelanggan": st.column_config.NumberColumn(format="%d"),
                    "Pelanggan (%)": st.column_config.NumberColumn(format="%.2f%%"),
                    "Median Pendapatan": st.column_config.NumberColumn(format="%,.0f"),
                    "Total Belanja": st.column_config.NumberColumn(format="%,.0f"),
                    "Belanja (%)": st.column_config.NumberColumn(format="%.2f%%"),
                    "Median Belanja": st.column_config.NumberColumn(format="%,.0f"),
                    "Web Visits/Bln": st.column_config.NumberColumn(format="%.2f"),
                    "Respons (%)": st.column_config.NumberColumn(format="%.2f%%"),
                },
            )

    with tab_conf:
        with st.container(border=True):
            c_title, c_toggle = st.columns([2.2, 1.3], vertical_alignment="center")
            with c_title:
                st.markdown(
                    '<p class="card-header">Visualisasi Paradoks Simpson: Kunjungan Web Bulanan vs Total Belanja</p>',
                    unsafe_allow_html=True,
                )
                st.markdown(
                    '<p class="card-sub">Kunjungan web tinggi berkumpul pada segmen berpendapatan lebih rendah; di kelas yang sama arahnya berbalik positif</p>',
                    unsafe_allow_html=True,
                )
            with c_toggle:
                color_mode = st.radio(
                    "Pewarnaan titik",
                    ["Warna menurut Segmen", "Warna menurut Status Anak"],
                    horizontal=True,
                    label_visibility="collapsed",
                    key="simpson_color_mode",
                )
            st.plotly_chart(chart_simpson_scatter(df_f, color_mode), width="stretch", theme=None, config={"displayModeBar": False})

        conf = metrics.get("confounders", {})
        wv_sp = conf.get("webvisits_vs_spending", {})
        wv_wp = conf.get("webvisits_vs_webpurchases", {})
        dl_sp = conf.get("deals_vs_spending", {})
        c15_sp = conf.get("cmp15_vs_spending", {})
        ch_ols = conf.get("channel_ols", {})
        kpis_m = metrics.get("kpis", {})

        row_i1_a, row_i1_b = st.columns(2, gap="medium")
        with row_i1_a:
            with st.container(border=True):
                st.markdown('<span class="insight-badge">INSIGHT 1 | PARADOKS SIMPSON (PLACE x PEOPLE)</span>', unsafe_allow_html=True)
                st.markdown('<p class="insight-title">Kunjungan Web Tidak Menurunkan Belanja</p>', unsafe_allow_html=True)
                st.markdown(
                    f'<p class="insight-body">Secara agregat, kunjungan situs web per bulan berkorelasi negatif dengan total belanja '
                    f'(r mentah = {fmt_dec(wv_sp.get("raw_r"), 3)}). Setelah pendapatan asli dan jumlah anak dikontrol pada n = {fmt_int(wv_sp.get("n"))} pelanggan, '
                    f'arahnya berbalik positif (partial r = +{fmt_dec(wv_sp.get("partial_r"), 3)}, p = {wv_sp.get("partial_p"):.2e}) dan mendorong transaksi web '
                    f'(partial r = +{fmt_dec(wv_wp.get("partial_r"), 3)}).</p>',
                    unsafe_allow_html=True,
                )
                st.markdown(
                    '<p class="insight-note">Confounder utama: Income dan Total_Children. Rumah tangga berpendapatan lebih rendah sering membuka web untuk mencari promo, namun daya belinya memang lebih kecil.</p>',
                    unsafe_allow_html=True,
                )

        with row_i1_b:
            with st.container(border=True):
                st.markdown('<span class="insight-badge">INSIGHT 2 | SELEKSI BALIK (PROMOTION x PEOPLE)</span>', unsafe_allow_html=True)
                st.markdown('<p class="insight-title">Dampak Kampanye Menyusut 64,6% Setelah Kontrol Confounder</p>', unsafe_allow_html=True)
                st.markdown(
                    f'<p class="insight-body">Sebelum dikontrol, setiap penerimaan kampanye tambahan (Cmp 1-5) berkaitan dengan tambahan belanja '
                    f'+{fmt_dec(c15_sp.get("raw_coef"), 1)} satuan (r = +{fmt_dec(c15_sp.get("raw_r"), 3)}). Setelah mengontrol Income asli, Total_Children, dan Tenure_Days, '
                    f'koefisiennya turun menjadi +{fmt_dec(c15_sp.get("ctrl_coef"), 1)} (partial r = +{fmt_dec(c15_sp.get("partial_r"), 3)}).</p>',
                    unsafe_allow_html=True,
                )
                st.markdown(
                    '<p class="insight-note">Batas kausalitas: tanpa eksperimen acak (A/B test), koefisien +143,4 belum membuktikan sebab akibat murni karena pelanggan setia lebih mudah menerima penawaran lanjutan.</p>',
                    unsafe_allow_html=True,
                )

        row_i2_a, row_i2_b = st.columns(2, gap="medium")
        with row_i2_a:
            with st.container(border=True):
                st.markdown('<span class="insight-badge">INSIGHT 3 | EKONOMI KAMPANYE (PROMOTION)</span>', unsafe_allow_html=True)
                st.markdown('<p class="insight-title">Pengiriman Massal Rugi; Target VIP Impas ke Atas</p>', unsafe_allow_html=True)
                st.markdown(
                    f'<p class="insight-body">Dengan parameter Z_CostContact = 3 dan Z_Revenue = 11, ambang impas adalah {fmt_pct(kpis_m.get("breakeven_rate_pct"), 2)}. '
                    f'Kampanye terakhir secara massal hanya mencapai {fmt_pct(kpis_m.get("response_rate_pct"), 2)} ({fmt_int(kpis_m.get("response_count"))}/2.228), '
                    f'menghasilkan selisih bersih {fmt_signed_int(kpis_m.get("mass_net_unit"))} unit. Sebaliknya, segmen VIP Tanpa Anak (n = 522) mencapai 31,80% '
                    f'dan mencatat surplus {fmt_signed_int(kpis_m.get("vip_net_unit"))} unit.</p>',
                    unsafe_allow_html=True,
                )
                st.markdown(
                    '<p class="insight-note">Model logistik terstandarisasi menunjukkan penggerak respons terkuat: riwayat menerima kampanye (OR = 2,59), Tenure_Days (OR = 2,01), dan Recency rendah (OR = 0,44).</p>',
                    unsafe_allow_html=True,
                )

        with row_i2_b:
            with st.container(border=True):
                st.markdown('<span class="insight-badge">INSIGHT 4 | NILAI TAMBAH KANAL (PLACE x PRODUCT)</span>', unsafe_allow_html=True)
                st.markdown('<p class="insight-title">Katalog Unggul di Nilai per Transaksi, Toko di Volume</p>', unsafe_allow_html=True)
                st.markdown(
                    f'<p class="insight-body">Toko fisik menyumbang 46,22% volume transaksi (12.906 dari 27.925), sedangkan Katalog hanya 21,22%. '
                    f'Namun pada regresi OLS yang mengontrol Income asli dan Total_Children (R2 = {fmt_dec(ch_ols.get("r2"), 3)}), setiap transaksi Katalog '
                    f'berkaitan dengan +{fmt_dec(ch_ols.get("coef_catalog"), 2)} satuan belanja, lebih dari 2x Toko (+{fmt_dec(ch_ols.get("coef_store"), 2)}) '
                    f'dan Web (+{fmt_dec(ch_ols.get("coef_web"), 2)}).</p>',
                    unsafe_allow_html=True,
                )
                st.markdown(
                    '<p class="insight-note">Catatan interpretasi: pembelanja produk bernilai tinggi (Wines dan Meat) cenderung memilih Katalog, sehingga koefisien kanal juga mencerminkan preferensi segmen.</p>',
                    unsafe_allow_html=True,
                )

        with st.container(border=True):
            st.markdown(
                '<p class="card-header">Ringkasan Uji Korelasi Mentah vs Korelasi Parsial (Data Income Asli, n = 2.202)</p>',
                unsafe_allow_html=True,
            )
            corr_rows = pd.DataFrame(
                [
                    {
                        "Pasangan Variabel": "NumWebVisitsMonth vs Total_Spending",
                        "Korelasi Mentah (r)": fmt_dec(wv_sp.get("raw_r"), 4),
                        "Confounder Dikontrol": "Income_Asli, Total_Children",
                        "Korelasi Parsial (r)": f"+{fmt_dec(wv_sp.get('partial_r'), 4)}",
                        "p-value Parsial": f"{wv_sp.get('partial_p'):.2e}",
                        "Interpretasi Bisnis": "Berbalik arah (Paradoks Simpson); kunjungan web tidak menurunkan belanja",
                    },
                    {
                        "Pasangan Variabel": "NumWebVisitsMonth vs NumWebPurchases",
                        "Korelasi Mentah (r)": fmt_dec(wv_wp.get("raw_r"), 4),
                        "Confounder Dikontrol": "Income_Asli, Total_Children",
                        "Korelasi Parsial (r)": f"+{fmt_dec(wv_wp.get('partial_r'), 4)}",
                        "p-value Parsial": f"{wv_wp.get('partial_p'):.2e}",
                        "Interpretasi Bisnis": "Pada pendapatan dan jumlah anak setara, kunjungan web mendorong transaksi web",
                    },
                    {
                        "Pasangan Variabel": "NumDealsPurchases vs Total_Spending",
                        "Korelasi Mentah (r)": fmt_dec(dl_sp.get("raw_r"), 4),
                        "Confounder Dikontrol": "Income_Asli, Total_Children",
                        "Korelasi Parsial (r)": f"+{fmt_dec(dl_sp.get('partial_r'), 4)}",
                        "p-value Parsial": f"{dl_sp.get('partial_p'):.2e}",
                        "Interpretasi Bisnis": "Diskon menarik rumah tangga berpenghasilan menengah ke bawah, bukan menurunkan belanja di kelas yang sama",
                    },
                    {
                        "Pasangan Variabel": "Total_Accepted_Cmp (1-5) vs Total_Spending",
                        "Korelasi Mentah (r)": f"+{fmt_dec(c15_sp.get('raw_r'), 4)}",
                        "Confounder Dikontrol": "Income_Asli, Total_Children, Tenure_Days",
                        "Korelasi Parsial (r)": f"+{fmt_dec(c15_sp.get('partial_r'), 4)}",
                        "p-value Parsial": f"{c15_sp.get('partial_p'):.2e}",
                        "Interpretasi Bisnis": "Sekitar 65% kemiringan mentah (+405,5 ke +143,4) berasal dari perbedaan pendapatan dan lama keanggotaan",
                    },
                ]
            )
            st.dataframe(corr_rows, width="stretch", hide_index=True)

        with st.container(border=True):
            st.markdown(
                '<p class="card-header">Data Lineage & Log Validasi Kualitas Data (14 Aturan Pembersihan)</p>',
                unsafe_allow_html=True,
            )
            st.markdown(
                '<p class="card-sub">Alur: marketing_campaign_peserta.csv (2.242 baris) -> hapus 2 duplikat identik & pisahkan konflik ID 3972 (2.240 unik, marketing_campaign_clean.csv) -> eksklusi 12 error domain kritis -> data_analitik_pelanggan.csv (2.228 baris, 4 segmen K-Means).</p>',
                unsafe_allow_html=True,
            )
            st.dataframe(cleaning_log, width="stretch", hide_index=True)


if __name__ == "__main__":
    main()
