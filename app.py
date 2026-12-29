import pandas as pd
import requests
import streamlit as st

st.set_page_config(
    page_title="Telegram Summarizer — Riwayat Ringkasan",
    page_icon="📝",
    layout="wide",
)

SUPABASE_URL = st.secrets["SUPABASE_URL"].rstrip("/")
SUPABASE_KEY = st.secrets["SUPABASE_KEY"]

@st.cache_data(ttl=30)
def fetch_history() -> list[dict]:
    url = f"{SUPABASE_URL}/rest/v1/summary_history"
    params = {"select": "*", "order": "created_at.desc"}
    headers = {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
    }
    resp = requests.get(url, params=params, headers=headers, timeout=20)
    resp.raise_for_status()
    return resp.json()

BOT_URL = "https://t.me/DocuPulse_bot"

st.title("Riwayat Ringkasan")
st.caption("Dashboard otomatis dari workflow n8n + Telegram + Supabase")

# Ganti blok tombol refresh lama dengan ini:
col_refresh, col_bot, _ = st.columns([1.2, 1.8, 3])
with col_refresh:
    if st.button("Refresh data", use_container_width=True):
        st.cache_data.clear()
with col_bot:
    st.link_button("Buka Bot Telegram", BOT_URL, use_container_width=True, type="primary")

try:
    rows = fetch_history()
except Exception as exc:
    st.error(f"Gagal mengambil data dari Supabase: {exc}")
    st.stop()

if not rows:
    st.info("Belum ada riwayat ringkasan di tabel summary_history.")
    st.stop()

df = pd.DataFrame(rows)
df["title_display"] = (
    df["title"] if "title" in df.columns else df.get("tittle", "Tanpa Judul")
).fillna("Tanpa Judul")
df["type_display"] = df.get("type", "Teks").fillna("Teks")
df["summary_display"] = df.get("summary", "").fillna("")
df["created_at_dt"] = pd.to_datetime(df["created_at"], utc=True, errors="coerce").dt.tz_convert(
    "Asia/Jakarta"
)

now_wib = pd.Timestamp.now(tz="Asia/Jakarta")
month_count = int(
    (
        (df["created_at_dt"].dt.year == now_wib.year)
        & (df["created_at_dt"].dt.month == now_wib.month)
    ).sum()
)

m1, m2 = st.columns(2)
m1.metric("Total ringkasan", len(df))
m2.metric("Bulan ini", month_count)

st.divider()

f1, f2 = st.columns([1, 2])
with f1:
    types = ["Semua"] + sorted(df["type_display"].unique().tolist())
    selected_type = st.selectbox("Filter tipe", types)
with f2:
    keyword = st.text_input("Cari judul / isi ringkasan", placeholder="Ketik kata kunci...")

filtered = df.copy()
if selected_type != "Semua":
    filtered = filtered[filtered["type_display"] == selected_type]
if keyword.strip():
    q = keyword.strip().lower()
    filtered = filtered[
        filtered["title_display"].str.lower().str.contains(q, na=False)
        | filtered["summary_display"].str.lower().str.contains(q, na=False)
    ]

st.subheader(f"History ({len(filtered)})")

for _, row in filtered.iterrows():
    created_str = (
        row["created_at_dt"].strftime("%d %b %Y, %H:%M WIB")
        if pd.notna(row["created_at_dt"])
        else "-"
    )
    header = f"[{row['type_display']}] {row['title_display']} — {created_str}"
    with st.expander(header):
        st.markdown(row["summary_display"])