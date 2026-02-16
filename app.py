import streamlit as st
import pandas as pd
import plotly.express as px
import os

# =====================================
# KONFIGURASI APLIKASI - LANGSUNG BUKA
# =====================================
st.set_page_config(
    page_title="🎓 Dashboard Analisis Kuesioner",
    layout="wide",
    page_icon="📊"
)

st.title("🎓 Dashboard Analisis Kuesioner Pembelajaran")
st.markdown("✅ Data dimuat otomatis dari `data_kuesioner.xlsx` | **113 responden**")
st.markdown("---")

# =====================================
# MEMUAT DATA OTOMATIS (TANPA UPLOAD)
# =====================================
@st.cache_data
def load_data():
    """Memuat dan memproses data kuesioner dari file Excel lokal"""
    file_path = "data_kuesioner.xlsx"
    
    # Validasi keberadaan file
    if not os.path.exists(file_path):
        st.error(f"""
        ❌ FILE TIDAK DITEMUKAN!
        
        Pastikan file **data_kuesioner.xlsx** berada di direktori yang sama dengan app.py
        Lokasi saat ini: `{os.getcwd()}`
        
        Struktur file yang diperlukan:
        - Sheet 'Kuesioner' (kolom: Partisipan, Q1-Q17)
        - Sheet 'Keterangan' (kolom: Singkatan, Deskripsi, Point)
        """)
        st.stop()
    
    try:
        # Baca sheet yang diperlukan
        df_kuesioner = pd.read_excel(file_path, sheet_name="Kuesioner")
        df_keterangan = pd.read_excel(file_path, sheet_name="Keterangan")
        
        # Buat mapping respons ke skor (handle spasi)
        df_keterangan["Singkatan"] = df_keterangan["Singkatan"].astype(str).str.strip()
        likert_map = dict(zip(df_keterangan["Singkatan"], df_keterangan["Point"]))
        
        # Validasi kolom pertanyaan
        required_cols = [f"Q{i}" for i in range(1, 18)]
        if not all(col in df_kuesioner.columns for col in required_cols):
            st.error("❌ Sheet 'Kuesioner' tidak memiliki kolom Q1-Q17")
            st.stop()
        
        # Konversi respons ke skor numerik
        df_num = df_kuesioner[["Partisipan"] + required_cols].copy()
        for col in required_cols:
            df_num[col] = (
                df_num[col]
                .astype(str)
                .str.strip()
                .map(likert_map)
                .fillna(0)  # Handle respons tidak terpetakan
            )
        
        # Mapping skor ke deskripsi untuk visualisasi
        score_to_desc = dict(zip(df_keterangan["Point"], df_keterangan["Deskripsi"]))
        
        return df_kuesioner, df_num, required_cols, score_to_desc, df_keterangan
    
    except Exception as e:
        st.error(f"❌ Kesalahan saat memproses data: {str(e)}")
        st.info("Periksa struktur file Excel: pastikan ada sheet 'Kuesioner' dan 'Keterangan'")
        st.stop()

# Load data secara otomatis
df_raw, df_num, question_cols, score_to_desc, df_keterangan = load_data()

# Preview data (opsional)
with st.expander("👀 Preview Data Mentah (5 Baris Pertama)"):
    st.dataframe(df_raw.head(), use_container_width=True)

# =====================================
# VISUALISASI 1: DISTRIBUSI SKOR KESELURUHAN
# =====================================
st.subheader("📊 Distribusi Jawaban Keseluruhan")
all_answers = df_num[question_cols].values.flatten()
all_answers = [x for x in all_answers if x != 0]  # Filter nilai 0 (tidak terpetakan)
dist_all = pd.Series(all_answers).value_counts().sort_index().reset_index()
dist_all.columns = ["Skor", "Frekuensi"]
dist_all["Deskripsi"] = dist_all["Skor"].map(score_to_desc)

col1, col2 = st.columns(2)
with col1:
    fig1 = px.bar(
        dist_all, 
        x="Skor", 
        y="Frekuensi",
        color="Skor",
        color_continuous_scale="Blues",
        title="Distribusi Frekuensi Skor"
    )
    st.plotly_chart(fig1, use_container_width=True)

with col2:
    fig2 = px.pie(
        dist_all,
        names="Deskripsi",
        values="Frekuensi",
        title="Proporsi Jawaban",
        hole=0.4,
        color="Skor",
        color_discrete_sequence=px.colors.sequential.RdBu_r
    )
    fig2.update_traces(textinfo="percent+label")
    st.plotly_chart(fig2, use_container_width=True)

# =====================================
# VISUALISASI 2: DISTRIBUSI PER PERTANYAAN
# =====================================
st.subheader("📈 Distribusi Jawaban per Pertanyaan")
dist_per_question = df_num[question_cols].apply(lambda x: x.value_counts()).fillna(0).sort_index()
dist_per_question = dist_per_question.T.reset_index().rename(columns={"index": "Pertanyaan"})
dist_melt = dist_per_question.melt(
    id_vars="Pertanyaan",
    var_name="Skor",
    value_name="Frekuensi"
)
dist_melt = dist_melt[dist_melt["Skor"] != 0]  # Filter skor 0

fig3 = px.bar(
    dist_melt,
    x="Pertanyaan",
    y="Frekuensi",
    color="Skor",
    title="Distribusi Jawaban per Pertanyaan (Stacked)",
    barmode="stack",
    color_continuous_scale="Viridis"
)
st.plotly_chart(fig3, use_container_width=True)

# =====================================
# VISUALISASI 3: RATA-RATA SKOR PER PERTANYAAN
# =====================================
st.subheader("⭐ Rata-rata Skor per Pertanyaan")
avg_scores = df_num[question_cols].mean().reset_index()
avg_scores.columns = ["Pertanyaan", "Rata-rata Skor"]
avg_scores = avg_scores.sort_values("Rata-rata Skor", ascending=False)

fig4 = px.bar(
    avg_scores,
    x="Pertanyaan",
    y="Rata-rata Skor",
    color="Rata-rata Skor",
    color_continuous_scale="RdYlGn",
    title="Rata-rata Skor per Pertanyaan (Skala 1-6)",
    text=avg_scores["Rata-rata Skor"].round(2)
)
fig4.update_layout(yaxis_range=[0, 6.5])
st.plotly_chart(fig4, use_container_width=True)

# =====================================
# VISUALISASI 4: KATEGORI RESPONS
# =====================================
st.subheader("🎯 Kategori Respons (Positif/Netral/Negatif)")

def categorize(x):
    if x >= 5: 
        return "Positif"  # SS (6) dan S (5)
    elif x == 4: 
        return "Netral"   # CS
    else: 
        return "Negatif"  # CTS (3), TS (2), STS (1)

# Filter nilai 0 sebelum kategorisasi
valid_scores = [x for x in df_num[question_cols].values.flatten() if x != 0]
categories = [categorize(x) for x in valid_scores]
cat_dist = pd.Series(categories).value_counts().reset_index()
cat_dist.columns = ["Kategori", "Frekuensi"]
cat_dist = cat_dist.sort_values(
    "Kategori", 
    key=lambda x: x.map({"Positif": 0, "Netral": 1, "Negatif": 2})
)

fig5 = px.bar(
    cat_dist,
    x="Kategori",
    y="Frekuensi",
    color="Kategori",
    color_discrete_map={"Positif": "#2ecc71", "Netral": "#f39c12", "Negatif": "#e74c3c"},
    title="Distribusi Kategori Respons",
    text="Frekuensi"
)
st.plotly_chart(fig5, use_container_width=True)

# =====================================
# INSIGHT OTOMATIS
# =====================================
st.markdown("---")
st.subheader("💡 Insight Utama")

col_a, col_b, col_c = st.columns(3)
with col_a:
    total_responden = len(df_num)
    st.metric("Total Responden", f"{total_responden} orang")
with col_b:
    rata_total = df_num[question_cols].mean().mean()
    st.metric("Rata-rata Keseluruhan", f"{rata_total:.2f}/6.00")
with col_c:
    persen_positif = (cat_dist[cat_dist["Kategori"] == "Positif"]["Frekuensi"].values[0] / cat_dist["Frekuensi"].sum()) * 100
    st.metric("Respons Positif", f"{persen_positif:.1f}%")

# Rekomendasi berdasarkan skor terendah
lowest_q = avg_scores.iloc[-1]["Pertanyaan"]
lowest_score = avg_scores.iloc[-1]["Rata-rata Skor"]
st.warning(f"⚠️ **Perhatian**: Pertanyaan {lowest_q} memiliki skor terendah ({lowest_score:.2f}/6.00). Perlu evaluasi lebih lanjut.")

# =====================================
# FOOTER
# =====================================
st.markdown("---")
st.markdown(
    """
    <div style='text-align: center; color: #666; padding: 15px; background-color: #f8f9fa; border-radius: 8px;'>
        📊 Dashboard Analisis Kuesioner | © 2026<br>
        <small>Data dimuat otomatis dari <code>data_kuesioner.xlsx</code> • Tidak diperlukan input manual</small>
    </div>
    """,
    unsafe_allow_html=True
)

# =====================================
# STYLE TAMBAHAN
# =====================================
st.markdown("""
<style>
    .stMetric {
        background-color: #f8f9fa;
        padding: 15px;
        border-radius: 10px;
        border-left: 4px solid #4e79a7;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05);
    }
    h1, h2, h3 {
        color: #2c3e50 !important;
    }
    div[data-testid="stExpander"] {
        background-color: #f8f9fa;
        border-radius: 8px;
    }
</style>
""", unsafe_allow_html=True)