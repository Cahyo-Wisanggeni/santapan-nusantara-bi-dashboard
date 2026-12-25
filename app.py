from __future__ import annotations

import json
import math
from datetime import date
from html import escape
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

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
STYLE_CSS = BASE_DIR / "assets" / "style.css"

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

# Token warna grafik. Nilainya sama dengan variabel di assets/style.css.
INK = "#14213D"
MUTED = "#52607A"
LINE = "#DCE3EF"
SURFACE = "#FFFFFF"
ACCENT = "#2350B5"
SOFT = "#A9BDE6"

# Empat warna segmen lolos uji buta warna dan penglihatan normal untuk semua pasangan.
SEGMENT_COLORS = {
    "VIP Tanpa Anak": "#2350B5",
    "Keluarga Mapan Omnichannel": "#1BAF9A",
    "Keluarga Besar Pemburu Diskon": "#E08A00",
    "Pembeli Hemat Kunjungan Web Tinggi": "#C2447A",
}
CHILD_COLORS = {"Tidak Punya Anak": "#183D8F", "Punya Anak": "#7FA6E8"}

EDU_ORDER = ["PhD", "Master", "Graduation", "2n Cycle", "Basic"]
AGE_ORDER = ["18-30", "31-45", "46-60", ">60"]
MARITAL_ORDER = ["Berpasangan", "Lajang", "Pernah Menikah", "Lainnya/Tidak Valid"]
MONTHS_ID = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]

CHANNELS = [("Toko fisik", "NumStorePurchases"), ("Situs web", "NumWebPurchases"), ("Katalog", "NumCatalogPurchases")]

PLOTLY_CONFIG = {"displayModeBar": False, "responsive": True}


def fmt_int(val: float | int | None) -> str:
    if val is None or pd.isna(val):
        return "-"
    return f"{int(round(float(val))):,}".replace(",", ".").replace("-", "\u2212")


def fmt_signed_int(val: float | int | None) -> str:
    if val is None or pd.isna(val):
        return "-"
    sign = "+" if round(float(val)) > 0 else ""
    return f"{sign}{fmt_int(val)}"


def fmt_dec(val: float | None, digits: int = 2) -> str:
    if val is None or pd.isna(val):
        return "-"
    s = f"{float(val):,.{digits}f}"
    return s.replace(",", "_").replace(".", ",").replace("_", ".").replace("-", "\u2212")


def fmt_signed_dec(val: float | None, digits: int = 2) -> str:
    if val is None or pd.isna(val):
        return "-"
    sign = "+" if float(val) > 0 else ""
    return f"{sign}{fmt_dec(val, digits)}"


def fmt_pct(val: float | None, digits: int = 2) -> str:
    if val is None or pd.isna(val):
        return "-"
    return f"{fmt_dec(val, digits)}%"


def fmt_p(val: float | None) -> str:
    """Nilai p dalam notasi ilmiah berformat Indonesia, misalnya 4,00 x 10^-14."""
    if val is None or pd.isna(val):
        return "-"
    mantissa, exponent = f"{float(val):.2e}".split("e")
    exp_txt = str(int(exponent)).replace("-", "\u2212")
    return f"{mantissa.replace('.', ',')} \u00d7 10<sup>{exp_txt}</sup>"


def fmt_date(val: date) -> str:
    return f"{val.day} {MONTHS_ID[val.month - 1]} {val.year}"


def inject_global_styles() -> None:
    st.html(f"<style>{STYLE_CSS.read_text(encoding='utf-8')}</style>")


def card(key: str, stretch: bool = False):
    """Kartu putih. Gayanya mengikuti class st-key-card-* di assets/style.css."""
    return st.container(key=f"card-{key}", height="stretch" if stretch else "content")


def card_heading(title: str, sub: str = "") -> None:
    sub_html = f'<p class="card-sub">{sub}</p>' if sub else ""
    st.html(f'<h2 class="card-title">{title}</h2>{sub_html}')


def show_chart(fig: go.Figure, key: str) -> None:
    st.plotly_chart(fig, width="stretch", theme=None, config=PLOTLY_CONFIG, key=key)


def html_table(headers: list[tuple[str, str]], rows: list[list[str]], label: str) -> None:
    """Tabel HTML yang membungkus teks panjang. Isi sel harus sudah aman sebagai HTML."""
    th = "".join(f'<th scope="col" class="{cls}">{name}</th>' for name, cls in headers)
    body = "".join(
        "<tr>" + "".join(f'<td class="{cls}">{cell}</td>' for cell, (_, cls) in zip(row, headers)) + "</tr>"
        for row in rows
    )
    st.html(
        f'<div class="table-wrap" tabindex="0" role="region" aria-label="{escape(label)}">'
        f"<table><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table></div>"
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


FILTER_DEFAULTS = {
    "f_segment": "Semua Segmen",
    "f_edu": "Semua Pendidikan",
    "f_child": "Semua Status Anak",
    "f_age": "Semua Usia",
    "f_marital": "Semua Status",
}


def count_active_filters() -> int:
    active = sum(st.session_state[key] != default for key, default in FILTER_DEFAULTS.items())
    return active + (tuple(st.session_state["f_date"]) != (MIN_DATE, MAX_DATE))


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
    if n_filtered == n_total:
        subtitle = f"PT Santapan Nusantara Retail. Seluruh {fmt_int(n_total)} pelanggan ditampilkan."
    else:
        subtitle = f"PT Santapan Nusantara Retail. Menampilkan {fmt_int(n_filtered)} dari {fmt_int(n_total)} pelanggan."

    with st.container(key="topbar"):
        col_brand, col_dl = st.columns([5, 1], vertical_alignment="center")
        with col_brand:
            st.html(
                f"""
                <div class="brand">
                  <div class="brand-mark" aria-hidden="true"><i></i><i></i><i></i></div>
                  <div><h1>Dashboard Pemasaran Pelanggan</h1><p>{subtitle}</p></div>
                </div>
                """
            )
        with col_dl:
            st.download_button(
                label="Unduh CSV",
                data=csv_bytes,
                file_name="santapan_nusantara_terfilter.csv",
                mime="text/csv",
                width="stretch",
                help="Unduh data pelanggan sesuai filter yang aktif",
            )


def filter_label(value: str) -> str:
    """Label filter sudah menyebut dimensinya, jadi opsi bawaan cukup ditulis Semua."""
    return "Semua" if value.startswith("Semua ") else SEGMENT_SHORT.get(value, value)


def render_filter_bar() -> None:
    n_active = count_active_filters()
    with st.container(key="filterbar"):
        c_date, c_seg, c_edu, c_child, c_age, c_marital, c_reset = st.columns(7)
        with c_date:
            st.date_input(
                "Periode pendaftaran",
                min_value=MIN_DATE,
                max_value=MAX_DATE,
                format="DD/MM/YYYY",
                key="f_date",
            )
        with c_seg:
            st.selectbox(
                "Segmen pelanggan",
                ["Semua Segmen"] + SEGMENT_ORDER,
                format_func=filter_label,
                key="f_segment",
            )
        with c_edu:
            st.selectbox("Tingkat pendidikan", ["Semua Pendidikan"] + EDU_ORDER, format_func=filter_label, key="f_edu")
        with c_child:
            st.selectbox("Status anak", ["Semua Status Anak", "Tidak Punya Anak", "Punya Anak"], format_func=filter_label, key="f_child")
        with c_age:
            st.selectbox("Kelompok usia (2014)", ["Semua Usia"] + AGE_ORDER, format_func=filter_label, key="f_age")
        with c_marital:
            st.selectbox("Status pernikahan", ["Semua Status"] + MARITAL_ORDER, format_func=filter_label, key="f_marital")
        with c_reset:
            st.button(
                f"Reset filter ({n_active})" if n_active else "Reset filter",
                on_click=reset_all_filters,
                disabled=n_active == 0,
                width="stretch",
                key="reset_btn",
            )


def render_kpi_strip(df_f: pd.DataFrame, df_all: pd.DataFrame) -> None:
    n_cust = len(df_f)
    n_all = len(df_all)
    is_filtered = n_cust < n_all

    total_spending = float(df_f["Total_Spending"].sum())
    all_spending = float(df_all["Total_Spending"].sum())
    spend_share = (total_spending / all_spending * 100.0) if all_spending else 0.0
    median_spend = float(df_f["Total_Spending"].median())

    inc_asli = df_f["Income_Asli"].dropna()
    n_inc_asli = len(inc_asli)
    median_inc = float(inc_asli.median()) if n_inc_asli > 0 else None
    base_median_inc = float(df_all["Income_Asli"].dropna().median())

    resp_count = int(df_f["Response"].sum())
    resp_rate = (resp_count / n_cust * 100.0) if n_cust > 0 else 0.0
    cost_u = n_cust * 3
    rev_u = resp_count * 11
    net_u = rev_u - cost_u
    need = math.ceil(cost_u / 11)

    total_purchases = int(df_f["Total_Purchases"].sum())
    aov = (total_spending / total_purchases) if total_purchases > 0 else 0.0

    if resp_count >= need:
        lead_note = f"{fmt_int(resp_count)} dari {fmt_int(n_cust)} pelanggan merespons. Titik impas {fmt_int(need)} respons sudah terlewati."
    else:
        lead_note = f"{fmt_int(resp_count)} dari {fmt_int(n_cust)} pelanggan merespons. Titik impas {fmt_int(need)} respons, kurang {fmt_int(need - resp_count)}."
    net_word = '<span class="good">Surplus</span>' if net_u >= 0 else '<span class="bad">Defisit</span>'

    spend_note = f"Median {fmt_int(median_spend)} per pelanggan"
    cust_note = "Seluruh basis analitik"
    inc_note = f"Dari {fmt_int(n_inc_asli)} data pendapatan asli"
    if is_filtered:
        spend_note = f"{fmt_pct(spend_share, 1)} dari basis, median {fmt_int(median_spend)}"
        cust_note = f"{fmt_pct(n_cust / n_all * 100.0, 1)} dari {fmt_int(n_all)} pelanggan"
        if median_inc is not None and base_median_inc > 0:
            diff = (median_inc - base_median_inc) / base_median_inc * 100.0
            inc_note = f"{fmt_signed_dec(diff, 1)}% dibanding basis, n = {fmt_int(n_inc_asli)}"

    scale_max = min(100.0, max(40.0, resp_rate * 1.15))
    st.html(
        f"""
        <div class="kpis">
          <div class="kpi-panel kpi-lead">
            <div>
              <div class="kpi-label">Respons kampanye terakhir</div>
              <div class="kpi-value">{fmt_pct(resp_rate, 2)}</div>
              <div class="meter">
                <div class="meter-fill" style="width:{resp_rate / scale_max * 100:.2f}%"></div>
                <div class="meter-mark" style="left:{BREAKEVEN_RATE / scale_max * 100:.2f}%"><span>Impas {fmt_pct(BREAKEVEN_RATE, 2)}</span></div>
              </div>
              <div class="kpi-note">{lead_note}</div>
            </div>
            <div>
              <div class="kpi-label">Selisih bersih kampanye</div>
              <div class="kpi-value">{fmt_signed_int(net_u)}</div>
              <div class="kpi-note">{net_word}. Biaya {fmt_int(cost_u)}, hasil {fmt_int(rev_u)} unit.</div>
            </div>
          </div>
          <div class="kpi-panel kpi-grid">
            <div>
              <div class="kpi-label">Total belanja (2 tahun)</div>
              <div class="kpi-value">{fmt_int(total_spending)}</div>
              <div class="kpi-note">{spend_note}</div>
            </div>
            <div>
              <div class="kpi-label">Pelanggan analitik</div>
              <div class="kpi-value">{fmt_int(n_cust)}</div>
              <div class="kpi-note">{cust_note}</div>
            </div>
            <div>
              <div class="kpi-label">Median pendapatan</div>
              <div class="kpi-value">{fmt_int(median_inc)}</div>
              <div class="kpi-note">{inc_note}</div>
            </div>
            <div>
              <div class="kpi-label">Nilai order rata-rata (AOV)</div>
              <div class="kpi-value">{fmt_dec(aov, 2)}</div>
              <div class="kpi-note">{fmt_int(total_purchases)} transaksi di 3 kanal</div>
            </div>
          </div>
        </div>
        """
    )


def render_funnel(n_cust: int, n_any_cmp: int, n_resp: int) -> None:
    any_rate = (n_any_cmp / n_cust * 100.0) if n_cust > 0 else 0.0
    last_from_any = (n_resp / n_any_cmp * 100.0) if n_any_cmp > 0 else 0.0
    overall_rate = (n_resp / n_cust * 100.0) if n_cust > 0 else 0.0

    def stage(name: str, value: int, width: float) -> str:
        return (
            f'<li><div class="funnel-head"><span>{name}</span><strong>{fmt_int(value)}</strong></div>'
            f'<div class="funnel-bar" aria-hidden="true"><i style="width:{width:.2f}%"></i></div></li>'
        )

    st.html(
        '<ol class="funnel">'
        + stage("Pelanggan analitik", n_cust, 100.0)
        + f'<li class="funnel-step"><b>{fmt_pct(any_rate, 1)}</b> pernah menerima kampanye</li>'
        + stage("Pernah menerima kampanye", n_any_cmp, any_rate)
        + f'<li class="funnel-step"><b>{fmt_pct(last_from_any, 1)}</b> di antaranya merespons kampanye terakhir</li>'
        + stage("Merespons kampanye terakhir", n_resp, overall_rate)
        + "</ol>"
    )


def apply_base_plotly_layout(fig: go.Figure, height: int = 290, margin_t: int = 30) -> go.Figure:
    fig.update_layout(
        height=height,
        margin=dict(l=4, r=8, t=margin_t, b=8),
        paper_bgcolor=SURFACE,
        plot_bgcolor=SURFACE,
        separators=",.",
        font=dict(family="Plus Jakarta Sans, Segoe UI, sans-serif", size=13, color=INK),
        barcornerradius=4,
        hovermode="closest",
        hoverlabel=dict(
            bgcolor=SURFACE,
            bordercolor=LINE,
            align="left",
            font=dict(family="Plus Jakarta Sans, Segoe UI, sans-serif", size=13, color=INK),
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.0,
            xanchor="left",
            x=0.0,
            itemsizing="constant",
            font=dict(size=13, color=INK),
        ),
    )
    fig.update_xaxes(
        showgrid=False,
        zeroline=False,
        linecolor=LINE,
        tickfont=dict(size=12, color=MUTED),
        title_font=dict(size=12.5, color=MUTED),
        automargin=True,
        title_standoff=10,
    )
    fig.update_yaxes(
        gridcolor="#E9EEF6",
        zeroline=False,
        tickfont=dict(size=12, color=MUTED),
        title_font=dict(size=12.5, color=MUTED),
        automargin=True,
        title_standoff=10,
    )
    return fig


def style_label_bars(fig: go.Figure) -> None:
    """Batang horizontal dengan label langsung: sumbu nilai disembunyikan."""
    fig.update_xaxes(showticklabels=False, showline=False, fixedrange=True)
    fig.update_yaxes(
        autorange="reversed",
        showgrid=False,
        ticks="",
        ticksuffix="  ",
        tickfont=dict(size=13, color=INK),
        fixedrange=True,
    )
    fig.update_traces(textposition="outside", cliponaxis=False, textfont=dict(size=13, color=INK), selector=dict(type="bar"))


def panel_title(fig: go.Figure, text: str, xref: str, yref: str = "paper", y: float = 1.0, x: float = 0.0) -> None:
    fig.add_annotation(
        text=text, xref=xref, yref=yref, x=x, y=y, xanchor="left", yanchor="bottom",
        yshift=6, align="left", showarrow=False, font=dict(size=12.5, color=MUTED),
    )


def add_breakeven(fig: go.Figure, xref: str = "x", yref: str = "paper") -> None:
    fig.add_shape(
        type="line", xref=xref, yref=yref, x0=BREAKEVEN_RATE, x1=BREAKEVEN_RATE, y0=0, y1=1,
        line=dict(color=MUTED, width=1.5, dash="6px,4px"), layer="above",
    )
    fig.add_annotation(
        text=f"Impas {fmt_pct(BREAKEVEN_RATE, 2)}", xref=xref, yref=yref, x=BREAKEVEN_RATE, y=1.0,
        xanchor="center", yanchor="bottom", yshift=6, showarrow=False, font=dict(size=12.5, color=INK),
    )


def chart_cohort_trend(df_f: pd.DataFrame) -> tuple[go.Figure, str]:
    monthly = (
        df_f.dropna(subset=["Dt_Customer_dt"])
        .groupby("YM", as_index=False)
        .agg(
            pelanggan=("Customer_Key", "count"),
            belanja=("Total_Spending", "sum"),
            respons=("Response", "sum"),
        )
        .sort_values("YM")
        .reset_index(drop=True)
    )
    monthly["resp_pct"] = np.where(monthly["pelanggan"] > 0, monthly["respons"] / monthly["pelanggan"] * 100.0, 0.0)
    ts = pd.to_datetime(monthly["YM"] + "-01")
    monthly["label"] = [f"{MONTHS_ID[t.month - 1]} {t.year}" for t in ts]

    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.17, row_heights=[0.5, 0.5])
    fig.add_trace(
        go.Bar(
            x=ts,
            y=monthly["belanja"],
            marker_color=SOFT,
            customdata=np.stack([monthly["label"], monthly["pelanggan"]], axis=-1),
            hovertemplate="<b>Daftar %{customdata[0]}</b><br>Belanja: %{y:,.0f}<br>Pelanggan baru: %{customdata[1]}<extra></extra>",
        ),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=ts,
            y=monthly["resp_pct"],
            mode="lines+markers",
            cliponaxis=False,
            line=dict(color=ACCENT, width=2),
            marker=dict(size=8, color=ACCENT, line=dict(color=SURFACE, width=1.5)),
            customdata=np.stack([monthly["label"], monthly["respons"], monthly["pelanggan"]], axis=-1),
            hovertemplate="<b>Daftar %{customdata[0]}</b><br>Respons: %{y:.2f}%<br>%{customdata[1]} dari %{customdata[2]} pelanggan<extra></extra>",
        ),
        row=2,
        col=1,
    )

    summary = "Setiap bulan mengelompokkan pelanggan menurut tanggal daftar."
    if len(monthly) >= 3:
        x_idx = np.arange(len(monthly), dtype=float)
        slope, intercept = np.polyfit(x_idx, monthly["resp_pct"].to_numpy(dtype=float), 1)
        fig.add_trace(
            go.Scatter(x=ts, y=slope * x_idx + intercept, mode="lines", line=dict(color=MUTED, width=1.5, dash="6px,4px"), hoverinfo="skip"),
            row=2,
            col=1,
        )
        if slope < 0:
            summary = "Pelanggan yang mendaftar lebih awal cenderung lebih responsif. Garis putus-putus adalah tren linear."
        else:
            summary = "Pelanggan yang mendaftar belakangan cenderung lebih responsif. Garis putus-putus adalah tren linear."

    apply_base_plotly_layout(fig, height=360, margin_t=26)
    fig.update_layout(showlegend=False, bargap=0.35)
    step = max(1, math.ceil(len(ts) / 4))
    ticks = list(range(0, len(ts), step))
    fig.update_xaxes(tickvals=[ts[i] for i in ticks], ticktext=[monthly["label"][i] for i in ticks], tickangle=0, fixedrange=True)
    fig.update_yaxes(tickformat=",.0f", rangemode="tozero", nticks=6, fixedrange=True, row=1, col=1)
    fig.update_yaxes(ticksuffix="%", rangemode="tozero", nticks=4, fixedrange=True, row=2, col=1)
    panel_title(fig, "Total belanja per kohort", xref="paper", yref="y domain")
    panel_title(fig, "Tingkat respons kampanye terakhir", xref="paper", yref="y2 domain")

    small = monthly[monthly["pelanggan"] < 10]
    if len(small) > 1:
        summary += f" {len(small)} dari {len(monthly)} bulan berisi kurang dari 10 pelanggan, jadi persentasenya mudah berayun."
    elif len(small) == 1 and len(monthly) >= 3 and small.index[0] == 0:
        first = small.iloc[0]
        fig.add_annotation(
            text=f"{first['label']} hanya {int(first['pelanggan'])} pelanggan", x=ts[0], y=first["resp_pct"], xref="x2", yref="y2",
            xanchor="left", yanchor="middle", xshift=9, showarrow=False, font=dict(size=12, color=MUTED), bgcolor=SURFACE,
        )
    return fig, summary


def chart_product_pareto(df_f: pd.DataFrame) -> tuple[go.Figure, str]:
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
    pdf["pct"] = pdf["total"] / grand * 100.0 if grand > 0 else 0.0
    pdf["cum_pct"] = pdf["pct"].cumsum()
    top2 = pdf.head(2)
    summary = f"{top2['kategori'][0]} dan {top2['kategori'][1]} menyumbang {fmt_pct(top2['pct'].sum(), 1)} dari total belanja."

    fig = go.Figure(
        go.Bar(
            y=pdf["kategori"],
            x=pdf["pct"],
            orientation="h",
            width=0.5,
            marker_color=[ACCENT if i < 2 else SOFT for i in range(len(pdf))],
            text=[fmt_pct(v, 1) for v in pdf["pct"]],
            customdata=np.stack([pdf["total"], pdf["cum_pct"]], axis=-1),
            hovertemplate="<b>%{y}</b><br>Belanja: %{customdata[0]:,.0f}<br>Pangsa: %{x:.1f}%<br>Kumulatif: %{customdata[1]:.1f}%<extra></extra>",
        )
    )
    apply_base_plotly_layout(fig, height=340)
    style_label_bars(fig)
    max_pct = float(pdf["pct"].max()) or 1.0
    fig.update_xaxes(range=[0, max_pct * 1.75])
    panel_title(fig, "Pangsa belanja", xref="x domain")
    fig.add_annotation(text="Kumulatif", xref="paper", yref="paper", x=1, y=1, xanchor="right", yanchor="bottom", yshift=6, showarrow=False, font=dict(size=12.5, color=MUTED))
    for _, row in pdf.iterrows():
        fig.add_annotation(text=fmt_pct(row["cum_pct"], 1), xref="paper", x=1, y=row["kategori"], xanchor="right", showarrow=False, font=dict(size=13, color=MUTED))
    return fig, summary


def chart_campaign_rates(df_f: pd.DataFrame) -> tuple[go.Figure, str]:
    cmp_cols = [
        ("Kampanye 1", "AcceptedCmp1"),
        ("Kampanye 2", "AcceptedCmp2"),
        ("Kampanye 3", "AcceptedCmp3"),
        ("Kampanye 4", "AcceptedCmp4"),
        ("Kampanye 5", "AcceptedCmp5"),
        ("Terakhir", "Response"),
    ]
    n_cust = len(df_f)
    cdf = pd.DataFrame([{"kampanye": label, "penerima": int(df_f[col].sum())} for label, col in cmp_cols])
    cdf["rate"] = cdf["penerima"] / n_cust * 100.0 if n_cust > 0 else 0.0

    above = cdf.loc[cdf["rate"] >= BREAKEVEN_RATE, "kampanye"].tolist()
    if above:
        summary = f"{len(above)} dari 6 kampanye mencapai ambang impas: {', '.join(above)}."
    else:
        best = cdf.loc[cdf["rate"].idxmax()]
        name = "kampanye terakhir" if best["kampanye"] == "Terakhir" else best["kampanye"]
        summary = f"Belum ada yang mencapai impas. Tertinggi {name}, {fmt_pct(best['rate'], 1)}."

    fig = go.Figure(
        go.Bar(
            y=cdf["kampanye"],
            x=cdf["rate"],
            orientation="h",
            width=0.5,
            marker_color=[ACCENT if label == "Terakhir" or r >= BREAKEVEN_RATE else SOFT for label, r in zip(cdf["kampanye"], cdf["rate"])],
            text=[fmt_pct(v, 1) for v in cdf["rate"]],
            customdata=cdf["penerima"],
            hovertemplate="<b>%{y}</b><br>Respons: %{x:.2f}%<br>Penerima: %{customdata:,.0f} pelanggan<extra></extra>",
        )
    )
    apply_base_plotly_layout(fig, height=340)
    style_label_bars(fig)
    fig.update_xaxes(range=[0, max(34.0, float(cdf["rate"].max()) * 1.3)])
    add_breakeven(fig)
    return fig, summary


def chart_segment_share(df_f: pd.DataFrame) -> tuple[go.Figure, str]:
    total = float(df_f["Total_Spending"].sum())
    rows = []
    for seg in SEGMENT_ORDER:
        sub = df_f[df_f["Segment"] == seg]
        if len(sub) == 0:
            continue
        spend = float(sub["Total_Spending"].sum())
        rows.append(
            {
                "segmen": SEGMENT_SHORT[seg],
                "belanja": spend,
                "pangsa": spend / total * 100.0 if total else 0.0,
                "resp_pct": float(sub["Response"].mean() * 100.0),
                "pelanggan": len(sub),
            }
        )
    sdf = pd.DataFrame(rows)
    above = sdf.loc[sdf["resp_pct"] >= BREAKEVEN_RATE, "segmen"].tolist()
    if len(above) == len(sdf):
        summary = "Semua segmen yang ditampilkan melewati ambang impas."
    elif above:
        summary = f"Hanya {' dan '.join(above)} yang melewati ambang impas." if len(above) < 3 else f"{len(above)} segmen melewati ambang impas."
    else:
        summary = "Belum ada segmen yang mencapai ambang impas."

    colors = [ACCENT if r >= BREAKEVEN_RATE else SOFT for r in sdf["resp_pct"]]
    fig = make_subplots(rows=2, cols=1, vertical_spacing=0.2)
    fig.add_trace(
        go.Bar(
            y=sdf["segmen"], x=sdf["pangsa"], orientation="h", width=0.62, marker_color=colors,
            text=[fmt_pct(v, 1) for v in sdf["pangsa"]],
            customdata=np.stack([sdf["belanja"], sdf["pelanggan"]], axis=-1),
            hovertemplate="<b>%{y}</b><br>Belanja: %{customdata[0]:,.0f}<br>Pangsa: %{x:.1f}%<br>Pelanggan: %{customdata[1]:,.0f}<extra></extra>",
        ),
        row=1, col=1,
    )
    fig.add_trace(
        go.Bar(
            y=sdf["segmen"], x=sdf["resp_pct"], orientation="h", width=0.62, marker_color=colors,
            text=[fmt_pct(v, 1) for v in sdf["resp_pct"]],
            customdata=sdf["pelanggan"],
            hovertemplate="<b>%{y}</b><br>Respons terakhir: %{x:.2f}%<br>Pelanggan: %{customdata:,.0f}<extra></extra>",
        ),
        row=2, col=1,
    )
    apply_base_plotly_layout(fig, height=340)
    fig.update_layout(showlegend=False)
    style_label_bars(fig)
    fig.update_xaxes(range=[0, float(sdf["pangsa"].max()) * 1.22 or 1.0], row=1, col=1)
    fig.update_xaxes(range=[0, max(38.0, float(sdf["resp_pct"].max()) * 1.22)], row=2, col=1)
    panel_title(fig, "Pangsa belanja", xref="x domain", yref="y domain")
    panel_title(fig, "Respons", xref="x2 domain", yref="y2 domain")
    add_breakeven(fig, xref="x2", yref="y2 domain")
    return fig, summary


def chart_people_children_edu(df_f: pd.DataFrame) -> go.Figure:
    grp = (
        df_f.groupby(["Education", "Has_Children"], as_index=False)
        .agg(median_spend=("Total_Spending", "median"), n=("Customer_Key", "count"))
    )
    fig = go.Figure()
    for status, color in CHILD_COLORS.items():
        sub = grp[grp["Has_Children"] == status].copy()
        sub["Education"] = pd.Categorical(sub["Education"], categories=EDU_ORDER, ordered=True)
        sub = sub.sort_values("Education")
        if len(sub) == 0:
            continue
        fig.add_trace(
            go.Bar(
                y=sub["Education"].astype(str),
                x=sub["median_spend"],
                orientation="h",
                name=status,
                marker=dict(color=color, line=dict(color=SURFACE, width=2)),
                text=[fmt_int(v) for v in sub["median_spend"]],
                customdata=sub["n"],
                hovertemplate="<b>%{y}</b>, " + status.lower() + "<br>Median belanja: %{x:,.0f}<br>n = %{customdata:,.0f}<extra></extra>",
            )
        )
    apply_base_plotly_layout(fig, height=350, margin_t=36)
    style_label_bars(fig)
    fig.update_layout(barmode="group", bargap=0.28, showlegend=True)
    fig.update_yaxes(categoryorder="array", categoryarray=EDU_ORDER)
    fig.update_xaxes(range=[0, float(grp["median_spend"].max()) * 1.16 or 1.0])
    return fig


def channel_summary(df_f: pd.DataFrame) -> str:
    totals = {label: float(df_f[col].sum()) for label, col in CHANNELS}
    grand = sum(totals.values())
    if grand <= 0:
        return "Belum ada transaksi pada filter ini."
    lead = max(totals, key=totals.get)
    return f"{lead} memegang volume terbesar, {fmt_pct(totals[lead] / grand * 100.0, 1)} dari {fmt_int(grand)} transaksi."


def render_channel_matrix(df_f: pd.DataFrame) -> None:
    """Matriks segmen x kanal. Semua batang memakai satu skala, jadi bisa dibandingkan ke segala arah."""
    segs = [seg for seg in SEGMENT_ORDER if (df_f["Segment"] == seg).any()]
    counts = df_f.groupby("Segment")[[col for _, col in CHANNELS]].sum().loc[segs]
    peak = float(counts.to_numpy().max()) or 1.0
    grand = float(counts.to_numpy().sum()) or 1.0
    head = "".join(
        f'<th scope="col">{label}<span>{fmt_pct(float(counts[col].sum()) / grand * 100.0, 1)} volume</span></th>' for label, col in CHANNELS
    )
    body = "".join(
        f'<tr><th scope="row">{SEGMENT_SHORT[seg]}</th>'
        + "".join(
            f'<td><strong>{fmt_int(counts.at[seg, col])}</strong><i style="width:{float(counts.at[seg, col]) / peak * 100.0:.2f}%"></i></td>'
            for _, col in CHANNELS
        )
        + "</tr>"
        for seg in segs
    )
    st.html(f'<table class="matrix"><thead><tr><td></td>{head}</tr></thead><tbody>{body}</tbody></table>')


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
                marker=dict(size=8, opacity=0.62, color=SEGMENT_COLORS[seg], line=dict(color=SURFACE, width=0.8)),
                customdata=np.stack(
                    [
                        s["Customer_Key"],
                        s["Education"],
                        s["Age"],
                        s["Total_Children"],
                        s["Dominant_Product"],
                        np.where(s["Response"] == 1, "Ya", "Tidak"),
                    ],
                    axis=-1,
                ),
                hovertemplate=(
                    "<b>" + SEGMENT_SHORT[seg] + "</b>, pelanggan %{customdata[0]}<br>"
                    "Pendapatan: %{x:,.0f}<br>Belanja: %{y:,.0f}<br>"
                    "Pendidikan: %{customdata[1]}, usia %{customdata[2]}, anak %{customdata[3]}<br>"
                    "Produk utama: %{customdata[4]}<br>Merespons kampanye terakhir: %{customdata[5]}<extra></extra>"
                ),
            )
        )
    apply_base_plotly_layout(fig, height=430, margin_t=40)
    fig.update_xaxes(title_text="Pendapatan tahunan asli", tickformat=",.0f", nticks=9)
    fig.update_yaxes(title_text="Total belanja (2 tahun)", tickformat=",.0f", rangemode="tozero")
    return fig


def chart_simpson_scatter(df_f: pd.DataFrame, color_mode: str) -> go.Figure:
    fig = go.Figure()
    if color_mode == "Segmen":
        groups = [(SEGMENT_SHORT[seg], SEGMENT_COLORS[seg], df_f[df_f["Segment"] == seg]) for seg in SEGMENT_ORDER]
    else:
        groups = [(status, color, df_f[df_f["Has_Children"] == status]) for status, color in CHILD_COLORS.items()]

    rng = np.random.default_rng(42)
    for label, color, sub in groups:
        if len(sub) == 0:
            continue
        jitter_x = sub["NumWebVisitsMonth"].to_numpy(dtype=float) + rng.uniform(-0.28, 0.28, size=len(sub))
        fig.add_trace(
            go.Scatter(
                x=jitter_x,
                y=sub["Total_Spending"],
                name=label,
                mode="markers",
                marker=dict(size=8, opacity=0.62, color=color, line=dict(color=SURFACE, width=0.8)),
                customdata=np.stack([sub["NumWebVisitsMonth"], sub["Total_Children"], sub["Segment"].map(SEGMENT_SHORT)], axis=-1),
                hovertemplate=(
                    "<b>%{customdata[2]}</b><br>"
                    "Kunjungan web per bulan: %{customdata[0]}<br>"
                    "Total belanja: %{y:,.0f}<br>"
                    "Anak: %{customdata[1]}<extra></extra>"
                ),
            )
        )

    apply_base_plotly_layout(fig, height=430, margin_t=40)
    fig.update_xaxes(title_text="Kunjungan situs web per bulan")
    fig.update_yaxes(title_text="Total belanja (2 tahun)", tickformat=",.0f", rangemode="tozero")
    return fig


def render_segment_table(df_f: pd.DataFrame) -> None:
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
        resp_pct = float(sub["Response"].mean() * 100.0)
        status = '<span class="good">Surplus</span>' if resp_pct >= BREAKEVEN_RATE else '<span class="bad">Defisit</span>'
        rows.append(
            [
                seg,
                fmt_int(n),
                fmt_pct(n / total_cust * 100.0 if total_cust else 0.0, 1),
                fmt_int(inc_asli.median() if len(inc_asli) else None),
                fmt_int(sp),
                fmt_pct(sp / total_spend * 100.0 if total_spend else 0.0, 1),
                fmt_int(sub["Total_Spending"].median()),
                fmt_dec(float(sub["NumWebVisitsMonth"].mean()), 2),
                fmt_pct(resp_pct, 2),
                status,
            ]
        )
    html_table(
        [
            ("Segmen", "key"),
            ("Pelanggan", "num"),
            ("Pangsa pelanggan", "num"),
            ("Median pendapatan", "num"),
            ("Total belanja", "num"),
            ("Pangsa belanja", "num"),
            ("Median belanja", "num"),
            ("Kunjungan web per bulan", "num"),
            ("Respons", "num"),
            ("Terhadap impas", "num"),
        ],
        rows,
        "Tabel profil segmen",
    )


def render_findings(df_all: pd.DataFrame, metrics: dict[str, Any]) -> None:
    conf = metrics.get("confounders", {})
    wv_sp = conf.get("webvisits_vs_spending", {})
    wv_wp = conf.get("webvisits_vs_webpurchases", {})
    c15_sp = conf.get("cmp15_vs_spending", {})
    ch_ols = conf.get("channel_ols", {})
    kpis_m = metrics.get("kpis", {})
    vip = df_all[df_all["Segment"] == "VIP Tanpa Anak"]
    vip_rate = float(vip["Response"].mean() * 100.0)
    shrink = (1.0 - c15_sp["ctrl_coef"] / c15_sp["raw_coef"]) * 100.0

    def finding(title: str, figs: list[tuple[str, str]], body: str, note: str) -> str:
        fig_html = "".join(
            f'<div><strong class="{"is-key" if i == len(figs) - 1 else ""}">{value}</strong><span>{label}</span></div>'
            for i, (value, label) in enumerate(figs)
        )
        return f'<article class="finding"><h3>{title}</h3><div class="finding-fig">{fig_html}</div><p>{body}</p><p class="note">{note}</p></article>'

    items = [
        finding(
            "Kunjungan web tidak menurunkan belanja",
            [(fmt_signed_dec(wv_sp.get("raw_r"), 3), "korelasi mentah"), (fmt_signed_dec(wv_sp.get("partial_r"), 3), "setelah dikontrol")],
            f"Secara agregat, kunjungan situs web per bulan berkorelasi negatif dengan total belanja. Setelah pendapatan asli dan jumlah anak "
            f"dikontrol pada {fmt_int(wv_sp.get('n'))} pelanggan, arahnya berbalik positif (p = {fmt_p(wv_sp.get('partial_p'))}). "
            f"Korelasi parsial dengan transaksi web juga positif, {fmt_signed_dec(wv_wp.get('partial_r'), 3)}.",
            "Ini Paradoks Simpson dengan confounder pendapatan dan jumlah anak. Rumah tangga berpendapatan lebih rendah sering membuka web untuk mencari promo, namun daya belinya memang lebih kecil.",
        ),
        finding(
            f"Dampak kampanye menyusut {fmt_pct(shrink, 1)} setelah confounder dikontrol",
            [(fmt_signed_dec(c15_sp.get("raw_coef"), 1), "belanja per kampanye, mentah"), (fmt_signed_dec(c15_sp.get("ctrl_coef"), 1), "setelah dikontrol")],
            f"Setiap penerimaan kampanye tambahan (kampanye 1 sampai 5) berkaitan dengan belanja yang lebih tinggi (r = {fmt_signed_dec(c15_sp.get('raw_r'), 3)}). "
            f"Setelah pendapatan asli, jumlah anak, dan lama keanggotaan dikontrol, kaitannya jauh lebih kecil (r parsial = {fmt_signed_dec(c15_sp.get('partial_r'), 3)}).",
            f"Tanpa eksperimen acak (A/B test), koefisien {fmt_signed_dec(c15_sp.get('ctrl_coef'), 1)} belum membuktikan sebab akibat karena pelanggan setia lebih mudah menerima penawaran lanjutan.",
        ),
        finding(
            "Pengiriman massal rugi, target VIP melewati impas",
            [(fmt_pct(kpis_m.get("response_rate_pct"), 2), "respons kirim massal"), (fmt_pct(vip_rate, 2), "respons VIP Tanpa Anak")],
            f"Dengan biaya kontak 3 dan hasil 11 per respons, ambang impas adalah {fmt_pct(kpis_m.get('breakeven_rate_pct'), 2)}. "
            f"Kampanye terakhir ke seluruh pelanggan menghasilkan selisih {fmt_signed_int(kpis_m.get('mass_net_unit'))} unit. "
            f"Segmen VIP Tanpa Anak (n = {fmt_int(len(vip))}) mencatat surplus {fmt_signed_int(kpis_m.get('vip_net_unit'))} unit.",
            "Pada model logistik terstandarisasi, kaitan terkuat dengan respons adalah riwayat menerima kampanye (OR = 2,59), lama keanggotaan (OR = 2,01), dan recency rendah (OR = 0,44).",
        ),
        finding(
            "Katalog unggul di nilai per transaksi, toko di volume",
            [(fmt_signed_dec(ch_ols.get("coef_web"), 2), "Web"), (fmt_signed_dec(ch_ols.get("coef_store"), 2), "Toko"), (fmt_signed_dec(ch_ols.get("coef_catalog"), 2), "Katalog")],
            f"Toko fisik menyumbang 46,22% volume (12.906 dari 27.925 transaksi), sedangkan katalog 21,22%. Pada regresi OLS yang mengontrol pendapatan asli "
            f"dan jumlah anak (R\u00b2 = {fmt_dec(ch_ols.get('r2'), 3)}), setiap transaksi katalog berkaitan dengan tambahan belanja lebih dari 2 kali toko maupun web.",
            "Pembelanja produk bernilai tinggi (Wines dan Meat) cenderung memilih katalog, sehingga koefisien kanal juga mencerminkan preferensi segmen.",
        ),
    ]
    st.html(f'<div class="findings">{"".join(items)}</div>')


def render_correlation_table(metrics: dict[str, Any]) -> None:
    conf = metrics.get("confounders", {})
    ctrl = "Pendapatan asli, jumlah anak"
    specs = [
        ("Kunjungan web per bulan dan total belanja", "webvisits_vs_spending", ctrl, "Berbalik arah (Paradoks Simpson). Kunjungan web tidak menurunkan belanja."),
        ("Kunjungan web per bulan dan transaksi web", "webvisits_vs_webpurchases", ctrl, "Pada pendapatan dan jumlah anak setara, kunjungan web lebih tinggi berkaitan dengan transaksi web lebih banyak."),
        ("Pembelian diskon dan total belanja", "deals_vs_spending", ctrl, "Diskon menarik rumah tangga berpenghasilan menengah ke bawah, bukan menurunkan belanja di kelas yang sama."),
        ("Kampanye diterima (1 sampai 5) dan total belanja", "cmp15_vs_spending", ctrl + ", lama keanggotaan", "Sekitar 65% kemiringan mentah (+405,5 ke +143,4) berasal dari perbedaan pendapatan dan lama keanggotaan."),
    ]
    rows = []
    for name, key, control, meaning in specs:
        m = conf.get(key, {})
        rows.append([name, fmt_signed_dec(m.get("raw_r"), 4), fmt_signed_dec(m.get("partial_r"), 4), fmt_p(m.get("partial_p")), control, meaning])
    html_table(
        [("Pasangan variabel", "key"), ("r mentah", "num"), ("r parsial", "num"), ("p parsial", "num"), ("Dikontrol", ""), ("Arti bagi bisnis", "wide")],
        rows,
        "Tabel korelasi mentah dan parsial",
    )


def render_data_audit(cleaning_log: pd.DataFrame) -> None:
    st.html(
        """
        <ol class="lineage">
          <li><strong>2.242 baris</strong><span>Data mentah, marketing_campaign_peserta.csv</span></li>
          <li><strong>2.240 unik</strong><span>2 duplikat identik dihapus, konflik ID 3972 dipisahkan (marketing_campaign_clean.csv)</span></li>
          <li><strong>2.228 pelanggan</strong><span>12 baris dengan error domain kritis dikeluarkan, lalu dibagi ke 4 segmen K-Means (data_analitik_pelanggan.csv)</span></li>
        </ol>
        """
    )
    columns = [
        ("no", "No.", "num"),
        ("variabel", "Variabel", "key"),
        ("kelompok_4p", "Kelompok", ""),
        ("temuan_masalah", "Temuan", "wide"),
        ("jumlah_baris_terdampak", "Baris", "num"),
        ("keputusan_tindakan", "Tindakan", "wide"),
        ("alasan", "Alasan", "wide"),
        ("hasil_verifikasi", "Hasil verifikasi", "wide"),
    ]
    rows = [
        [
            fmt_int(row[col]) if cls == "num" else escape(str(row[col])).replace("_", "_<wbr>")
            for col, _, cls in columns
        ]
        for _, row in cleaning_log.iterrows()
    ]
    html_table([(label, cls) for _, label, cls in columns], rows, "Tabel log pembersihan data")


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

    render_filter_bar()

    if len(df_f) == 0:
        with card("kosong"):
            card_heading(
                "Tidak ada pelanggan yang cocok dengan filter ini",
                f"Pendaftaran {fmt_date(start_d)} sampai {fmt_date(end_d)}, {st.session_state['f_segment']}, "
                f"{st.session_state['f_edu']}, {st.session_state['f_child']}, {st.session_state['f_age']}, {st.session_state['f_marital']}. "
                "Longgarkan salah satu filter, atau reset semuanya.",
            )
            st.button("Reset semua filter", type="primary", on_click=reset_all_filters, key="empty_reset_btn")
        st.stop()

    render_kpi_strip(df_f=df_f, df_all=df)

    tab_exec, tab_4p, tab_conf = st.tabs(
        [
            "Ringkasan Eksekutif 4P",
            "Analisis 4P & Segmentasi",
            "Korelasi, Confounder & Audit Data",
        ]
    )

    with tab_exec:
        col_funnel, col_trend = st.columns([1, 1.9], gap="small")
        with col_funnel, card("funnel", stretch=True):
            card_heading("Funnel konversi kampanye", "Dari basis pelanggan sampai respons kampanye terakhir.")
            render_funnel(
                n_cust=len(df_f),
                n_any_cmp=int((df_f["Total_Accepted_All"] > 0).sum()),
                n_resp=int(df_f["Response"].sum()),
            )
        with col_trend, card("kohort", stretch=True):
            fig, summary = chart_cohort_trend(df_f)
            card_heading("Belanja dan respons menurut bulan pendaftaran", summary)
            show_chart(fig, "chart_kohort")

        with st.container(key="row3"):
            col_b1, col_b2, col_b3 = st.columns(3, gap="small")
            with col_b1, card("product", stretch=True):
                fig, summary = chart_product_pareto(df_f)
                card_heading("Product: belanja per kategori", summary)
                show_chart(fig, "chart_product")
            with col_b2, card("promotion", stretch=True):
                fig, summary = chart_campaign_rates(df_f)
                card_heading("Promotion: respons 6 kampanye", summary)
                show_chart(fig, "chart_promotion")
            with col_b3, card("segmen", stretch=True):
                fig, summary = chart_segment_share(df_f)
                card_heading("Segmen: belanja dan respons", summary)
                show_chart(fig, "chart_segmen")

    with tab_4p:
        r1_left, r1_right = st.columns(2, gap="small")
        with r1_left, card("people", stretch=True):
            card_heading(
                "People (PB1): median belanja menurut pendidikan dan status anak",
                "Median dipakai karena distribusi belanja menceng ke kanan (skewness 0,86 pada seluruh basis).",
            )
            show_chart(chart_people_children_edu(df_f), "chart_people")
        with r1_right, card("place", stretch=True):
            coef = metrics.get("confounders", {}).get("channel_ols", {}).get("coef_catalog")
            card_heading(
                "Place (PB4): jumlah transaksi per kanal dan segmen",
                f"{channel_summary(df_f)} Pada regresi OLS seluruh basis, katalog bernilai {fmt_signed_dec(coef, 2)} belanja per transaksi.",
            )
            render_channel_matrix(df_f)

        with card("pendapatan"):
            card_heading(
                "Pendapatan dan total belanja menurut segmen (PB1 dan PB2)",
                "Setiap titik adalah satu pelanggan. Hanya pendapatan asli yang ditampilkan, tanpa nilai imputasi.",
            )
            show_chart(chart_income_vs_spending(df_f), "chart_pendapatan")

        with card("profil"):
            card_heading("Profil segmen K-Means", f"Mengikuti filter aktif. Ambang impas respons {fmt_pct(BREAKEVEN_RATE, 2)}.")
            render_segment_table(df_f)

    with tab_conf:
        with card("simpson"):
            c_title, c_toggle = st.columns([2.4, 1], vertical_alignment="top")
            with c_title:
                card_heading(
                    "Paradoks Simpson: kunjungan web dan total belanja",
                    "Kunjungan web tinggi berkumpul pada segmen berpendapatan lebih rendah. Di kelas yang sama, arahnya berbalik positif. Titik digeser sedikit agar tidak bertumpuk.",
                )
            with c_toggle:
                color_mode = st.radio("Warnai titik menurut", ["Segmen", "Status anak"], horizontal=True, key="simpson_color_mode")
            show_chart(chart_simpson_scatter(df_f, color_mode), "chart_simpson")

        with card("temuan"):
            card_heading(
                "Empat temuan utama",
                f"Dihitung dari seluruh basis {fmt_int(len(df))} pelanggan, jadi angkanya tidak berubah saat filter dipakai.",
            )
            render_findings(df, metrics)

        with card("korelasi"):
            card_heading("Korelasi mentah dan parsial", "Dihitung dari 2.202 pelanggan dengan data pendapatan asli.")
            render_correlation_table(metrics)

        with card("audit"):
            card_heading("Asal data dan log pembersihan", f"{len(cleaning_log)} catatan pembersihan dan validasi, dari data mentah sampai data analitik.")
            render_data_audit(cleaning_log)


if __name__ == "__main__":
    main()
