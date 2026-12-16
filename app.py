"""
Dashboard Final Project Data Mining and Visualization - Kelompok 13
Sistem Rekomendasi Belanja Berbasis Segmentasi Pelanggan dan Hybrid Recommendation

Jalankan:  streamlit run app.py
"""
import random

import networkx as nx
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="MerchWise | Kelompok 13", page_icon="🛍️", layout="wide")

import engine as E  # noqa: E402
import notebook_results as NB  # noqa: E402
from theme import (AMBER, BLUE, COLORWAY, INK, ROLE_COLOR, ROSE, TEAL, VIOLET, H, idn, inject_css,  # noqa: E402
                   interp, kpi_row, pc, rec_cards, section, style_fig)

inject_css()

PAGES = ["Beranda", "Insight Pelanggan", "Segmen Pelanggan", "Pola Belanja", "Simulator Pelanggan", "Perbandingan Strategi"]
ICONS = ["🏠", "📊", "👥", "🛒", "✨", "🏆"]


@st.cache_resource(show_spinner=False)
def build_core(kind, content, name):
    return E.prepare(E.load_dataframe(kind, content=content, name=name, local_path="data/demo_sintetis.xlsx"))


@st.cache_resource(show_spinner=False)
def build_rules(key, _D):
    return E.mine_all(_D, 0.01, 0.30, 3, "fpgrowth")


st.session_state.setdefault("page", PAGES[0])
with st.sidebar:
    st.markdown(H('<div class="brand"><div class="logo">🛍️</div><div class="t">MERCHWISE</div>'
                  '<div class="s">Turn Retail Data Into Smart Decisions.</div></div>'), unsafe_allow_html=True)
    st.markdown('<div class="navlabel">Menu</div>', unsafe_allow_html=True)
    for i, p in enumerate(PAGES):
        on = st.session_state["page"] == p
        if st.button(f"{ICONS[i]}  {p}", key=("navon_" if on else "nav_") + str(i)):
            st.session_state["page"] = p
            st.rerun()
    st.markdown("---")
    with st.expander("🗂️ Sumber data"):
        src = st.radio("Sumber", ["Google Sheets (proyek)", "Upload file", "Demo sintetis"])
        up = st.file_uploader("File .xlsx atau .csv", type=["xlsx", "csv"]) if src == "Upload file" else None
page = st.session_state["page"]

if src == "Upload file" and up is None:
    st.info("📤 Unggah file transaksi pada menu Sumber data.")
    st.stop()
try:
    with st.spinner("Menyiapkan insight, mohon tunggu sebentar..."):
        kind = {"Upload file": "upload", "Demo sintetis": "local"}.get(src, "url")
        D = build_core(kind, up.getvalue() if up else None, up.name if up else "")
        R = build_rules(D["key"], D)
except Exception as exc:  # noqa: BLE001
    st.error(f"Data belum dapat dimuat: {exc}")
    st.stop()

S, ROLES, SEG, PROF = D["summary"], D["roles"], D["seg_summary"], D["cluster_profile"]
CLUSTERS = sorted(PROF.index)
own = src == "Google Sheets (proyek)"


def cinfo(c):
    return E.ROLE_INFO[ROLES[c]]


def cname(c):
    return cinfo(c)["nama"]


def ccolor(c):
    return ROLE_COLOR[ROLES[c]]


CMAP = {cname(c): ccolor(c) for c in CLUSTERS}
NOBAR = {"displayModeBar": False}
STRATEGI = {
    "hi": ["👑 Program loyalitas bertingkat", "🎁 Akses awal produk baru", "🛒 Paket produk pelengkap"],
    "mid": ["📦 Bundel hemat di keranjang", "⏰ Pengingat beli ulang", "🎯 Bonus belanja minimum untuk naik kelas"],
    "lo": ["💌 Kampanye “kami kangen kamu”", "⏳ Voucher berbatas waktu", "🔥 Tampilkan produk terlaris"],
}


def chart(fig, h=380, legend=False):
    st.plotly_chart(style_fig(fig, h, legend), config=NOBAR)


def persona(c):
    i, p = cinfo(c), PROF.loc[c]
    return H(f"""<div class="persona" style="--c:{ccolor(c)}"><div class="pe">{i["emoji"]}</div>
      <div class="pn">{i["nama"]}</div><div class="pf">Cluster {c} · {i["formal"]}</div><div class="pd" style="min-height:64px">{i["desc"]}</div>
      <div class="row"><span>👥 Pelanggan</span><span>{idn(p["Jumlah_Customer"])} ({p["Persentase"]:.1f}%)</span></div>
      <div class="row"><span>🕒 Terakhir belanja</span><span>{idn(p["Recency"], 0)} hari lalu</span></div>
      <div class="row"><span>🔁 Frekuensi</span><span>{idn(p["Frequency"], 1)} transaksi</span></div>
      <div class="row"><span>💰 Total belanja</span><span>{idn(p["Monetary"], 0)}</span></div></div>""")


def page_home():
    from gemes import PINK, PEACH, BUTTER, MINT, SKY, LAV, section, kpi_row, bubble
    st.markdown(H('''
    <div class="shop"><div class="awning"></div><div class="shop-body">
      <div class="float f1">🧁</div><div class="float f2">🎀</div><div class="float f3">🛍️</div><div class="float f4">💖</div>
      <span class="tag">Final Project · Data Mining &amp; Visualization · Kelompok 13</span>
      <h1>MERCHWISE 🛒</h1><span class="tag">Turn Retail Data Into Smart Decisions.</span>
      <div class="sub">Rekomendasi Belanja Berbasis <b>Segmentasi Pelanggan</b> dan <b>Hybrid Recommendation</b>.</div>
      <div class="chips"><span>👥 Kenali pelanggan</span><span>🛒 Baca pola belanja</span><span>✨ Coba rekomendasi</span></div>
    </div></div>'''), unsafe_allow_html=True)
    kpi_row([("Total penjualan", idn(S["revenue"]), "seluruh periode", ROSE), ("Transaksi", idn(S["invoices"]), "invoice", BLUE),
             ("Pelanggan", idn(S["customers"]), "teridentifikasi", TEAL), ("Produk", idn(S["products"]), "dalam katalog", AMBER)])
    top = SEG["Pct_Penjualan"].idxmax()
    interp(f"<b>{cname(top)}</b> hanya {SEG.loc[top, 'Pct_Pelanggan']:.0f}% dari pelanggan, tetapi menyumbang "
           f"<b>{SEG.loc[top, 'Pct_Penjualan']:.0f}% penjualan</b> pelanggan teridentifikasi.", "Temuan utama")
    cols = st.columns(3)
    for col, (em, t, to) in zip(cols, [("👥", "Siapa pelanggan Anda?", 2), ("🛒", "Apa yang dibeli bersamaan?", 3), ("✨", "Coba rekomendasinya", 4)]):
        if col.button(f"{em} {t}", key=f"go{to}", use_container_width=True):
            st.session_state["page"] = PAGES[to]
            st.rerun()


def page_insight():
    section("Insight Pelanggan", "Kapan, di mana, dan apa yang paling diminati")
    pick = st.multiselect("🌍 Pilih negara (kosong = semua)", sorted(D["df_clean"]["Country"].dropna().unique()))
    a = E.eda_aggregates(D, pick)
    if not a["n_rows"]:
        st.info("Tidak ada transaksi.")
        return
    kpi_row([("Penjualan", idn(a["revenue"]), "sesuai pilihan", ROSE), ("Transaksi", idn(a["n_inv"]), "invoice", BLUE),
             ("Rata-rata per transaksi", idn(a["revenue"] / a["n_inv"]), "nilai keranjang", TEAL)])
    opt = {"💰 Penjualan": "Total_Penjualan", "🧾 Transaksi": "Jumlah_Transaksi", "👥 Pelanggan": "Pelanggan"}
    m = opt[st.radio("Tren bulanan", list(opt), horizontal=True)]
    mo = a["monthly"]
    chart(px.area(mo, x="Bulan", y=m, markers=True, color_discrete_sequence=[ROSE]))
    best = mo.loc[mo[m].idxmax()]
    interp(f"Puncaknya pada <b>{best['Bulan']}</b> ({idn(best[m])}). Siapkan stok dan kampanye sebelum periode ramai ini. "
           "Bulan pertama atau terakhir data bisa saja belum penuh.")
    c1, c2 = st.columns([1, 3])
    n = c1.slider("Jumlah produk", 5, 15, 8)
    by = c1.radio("Urutkan menurut", ["Frekuensi", "Total_Penjualan"], format_func=lambda x: "Paling sering dibeli" if x == "Frekuensi" else "Penjualan terbesar")
    tp = a["top_products"].nlargest(n, by)
    with c2:
        chart(px.bar(tp[::-1], x=by, y="Itemname", orientation="h", color_discrete_sequence=[BLUE], title="Produk favorit"), 420)
    interp(f"<b>{tp.iloc[0]['Itemname']}</b> berada di urutan teratas. Jadikan produk ini daya tarik di halaman utama atau etalase depan.")
    if a["has_hour"]:
        dh = a["dow_hour"].pivot_table(index="Hari", columns="Jam", values="Invoice", fill_value=0)
        days = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
        dh.index = [days[i] for i in dh.index]
        chart(px.imshow(dh, aspect="auto", color_continuous_scale=["#FFF3F7", ROSE], title="Waktu paling ramai"), 340)
        d, j = dh.stack().idxmax()
        interp(f"Waktu tersibuk adalah <b>{d} sekitar pukul {j}.00</b>. Jadwalkan promo dan notifikasi sesaat sebelumnya.")


def page_segment():
    section("Segmentasi Pelanggan", "Tiga karakter pelanggan dan cara memperlakukannya")
    for col, c in zip(st.columns(len(CLUSTERS)), CLUSTERS):
        col.markdown(persona(c), unsafe_allow_html=True)
    sh = pd.DataFrame([{"Segmen": cname(c), "Ukuran": k, "Persen": SEG.loc[c, v]} for c in CLUSTERS
                       for k, v in (("% pelanggan", "Pct_Pelanggan"), ("% penjualan", "Pct_Penjualan"))])
    chart(px.bar(sh, x="Segmen", y="Persen", color="Ukuran", barmode="group", text_auto=".0f",
                 color_discrete_sequence=[BLUE, ROSE], title="Siapa penyumbang penjualan terbesar?"), 360, True)
    zm = D["zmeans"].copy()
    zm.index = [cname(c) for c in zm.index]
    hm = px.imshow(zm, text_auto=".2f", aspect="auto", color_continuous_scale=["#3F78B5", "#FBF7F4", ROSE], zmin=-1.6, zmax=1.6,
                   title="Rata-rata skor standar (z-score) per segmen")
    hm.update_coloraxes(showscale=False)
    chart(hm)
    interp("Merah berarti di atas rata-rata, biru di bawah rata-rata. Untuk Recency, angka tinggi berarti sudah lama tidak belanja.")

    section("Panduan Tindakan", "Pilih segmen untuk melihat strateginya")
    c = st.radio("Segmen", CLUSTERS, horizontal=True, format_func=lambda x: f"{cinfo(x)['emoji']} {cname(x)}")
    c1, c2 = st.columns(2)
    with c1:
        interp(STRATEGI[ROLES[c]], f"Strategi untuk {cname(c)}")
        ids = D["rfm"].query("Cluster == @c")
        st.download_button("📥 Unduh daftar pelanggan segmen ini", ids.to_csv(index=False), f"segmen_{c}.csv", "text/csv")
    with c2:
        sp = D["seg_products"].query("Cluster == @c").head(7)
        chart(px.bar(sp[::-1], x="Invoice", y="Itemname", orientation="h", color_discrete_sequence=[ccolor(c)], title="Produk favorit segmen"), 340)
    st.markdown("#### 🧮 Simulasi dampak kampanye")
    a, b = st.columns(2)
    reach = a.slider("Pelanggan segmen yang merespons (%)", 1, 50, 10)
    extra = b.slider("Tambahan transaksi per responden", 1, 5, 1)
    n = int(SEG.loc[c, "Pelanggan"] * reach / 100)
    gain = n * extra * SEG.loc[c, "Nilai_per_Invoice"]
    kpi_row([("Responden", idn(n), "pelanggan", BLUE), ("Potensi tambahan", idn(gain), "penjualan", ROSE),
             ("Setara", f"{gain / SEG['Penjualan'].sum() * 100:.1f}%", "dari penjualan segmen gabungan", TEAL)])
    st.caption("Ini simulasi berdasarkan asumsi slider dan rata-rata nilai transaksi historis, bukan prediksi.")


def page_basket():
    section("Pola Belanja", "Produk yang sering dibeli bersamaan, untuk ide paket dan tata letak")
    key = st.radio("Lihat pola dari", ["global"] + CLUSTERS, horizontal=True,
                   format_func=lambda x: "🌐 Semua pelanggan" if x == "global" else f"{cinfo(x)['emoji']} {cname(x)}")
    rules = R["lists"].get(key, [])
    if not rules:
        st.info("Belum ada pola yang cukup kuat untuk pilihan ini.")
        return
    prods = sorted({p for r in rules for p in r[0]}, key=lambda p: -D["item_pop"].get(p, 0))
    p = st.selectbox("🔎 Kalau pelanggan membeli...", prods)
    found = {}
    for ant, cons, conf, lift, sup, _ in rules:
        if ant == {p}:
            for q in cons:
                if q not in found or conf > found[q][0]:
                    found[q] = (conf, lift)
    top = sorted(found.items(), key=lambda x: -x[1][0])[:6]
    if not top:
        st.info("Produk ini baru membentuk pola bila dibeli bersama produk lain. Coba produk lain.")
        return
    t = pd.DataFrame([{"Produk": q, "Peluang": v[0] * 100} for q, v in top])
    fig = px.bar(t[::-1], x="Peluang", y="Produk", orientation="h", text_auto=".0f", color_discrete_sequence=[TEAL],
                 title="...berapa persen yang juga membeli produk ini?")
    chart(fig, 340)
    q, (conf, lift) = top[0]
    interp(f"Sekitar <b>{conf * 10:.0f} dari 10</b> pembeli {p} juga membeli <b>{q}</b>, {lift:.1f} kali lebih sering daripada biasanya.",
           "Ide paket bundling")


def segment_of(rec, freq, mon):
    """Centroid terdekat pada skala yang sama dengan K-Means."""
    log = D["rfm_log"][["Recency", "Frequency", "Monetary"]]
    x = pd.Series({"Recency": rec, "Frequency": np.log1p(freq), "Monetary": np.log1p(mon)})
    z = (x - log.mean()) / log.std(ddof=0)
    return int(((D["zmeans"] - z) ** 2).sum(axis=1).idxmin())


def page_simulator():
    section("Simulator Pelanggan", "Masukkan karakter pelanggan dan lihat hasilnya secara langsung")
    t1, t2 = st.tabs(["🆕 Racik pelanggan sendiri", "🔎 Pelanggan terdaftar"])
    with t1:
        preset = {"✏️ Bebas": (60, 3, 800), "👑 Sering & royal": (10, 12, 6000), "🛍️ Sesekali": (50, 2, 600), "💤 Lama menghilang": (260, 1, 300)}
        pr = st.radio("Mulai dari contoh", list(preset), horizontal=True)
        r0, f0, m0 = preset[pr]
        a, b, d = st.columns(3)
        rec = a.slider("🕒 Hari sejak belanja terakhir", 1, 375, r0, key=f"r{pr}")
        freq = b.slider("🔁 Jumlah transaksi", 1, 50, f0, key=f"f{pr}")
        mon = d.number_input("💰 Total belanja", 0, 500000, m0, 100, key=f"m{pr}")
        cart = st.multiselect("🛒 Isi keranjang (opsional)", D["items"], max_selections=10)
        c = segment_of(rec, freq, mon)
        x, y = st.columns([1, 2])
        x.markdown(persona(c), unsafe_allow_html=True)
        with y:
            interp(STRATEGI[ROLES[c]], f"{cinfo(c)['emoji']} Masuk segmen {cname(c)}")
            if cart:
                df = E.recommend(D, R, set(cart), E.history_vector(D, cart), c, alpha=0.3, top_n=6)
                st.markdown("**🎁 Cocok ditawarkan:**")
                if df.empty:
                    st.info("Belum ada rekomendasi untuk keranjang ini.")
                else:
                    rec_cards(df)
            else:
                st.markdown("**🔥 Favorit segmen ini** (isi keranjang untuk rekomendasi personal)")
                for s in D["seg_products"].query("Cluster == @c").head(6)["Itemname"]:
                    st.markdown(f"- {s}")
    with t2:
        cid = st.selectbox("ID pelanggan", D["cust_summary"]["CustomerID"].astype(int).tolist())
        c = D["cust_cluster"][cid]
        how = st.radio("Cara merekomendasikan", ["Umum", "Sesuai segmen"], horizontal=True)
        k = st.slider("Jumlah rekomendasi", 3, 10, 6)
        st.markdown(f"**{cinfo(c)['emoji']} {cname(c)}** · pernah membeli {len(D['history'][cid])} jenis produk")
        df = E.recommend_customer(D, R, cid, top_n=k, cluster_based=how != "Umum", alpha=0.3 if how == "Umum" else 0.5)
        hits = D["gt_test"].get(cid, set())
        rec_cards(df, hits=hits, badge="Terbukti dibeli kemudian")
        if hits:
            st.success(f"🎯 {len(set(df['Produk']) & hits)} dari {len(df)} rekomendasi benar-benar dibeli pada periode berikutnya.")


def page_compare():
    section("Perbandingan Strategi", "Cara mana yang paling sesuai dengan tujuan bisnis Anda?")
    if not own:
        st.warning("Angka di halaman ini berasal dari dataset proyek, bukan dari data yang sedang dipakai.")
    goal = st.radio("🎯 Tujuan Anda", ["Rekomendasi paling tepat", "Lebih banyak produk dikenalkan"], horizontal=True)
    col = "NDCG@10" if goal.startswith("Rekomendasi") else "Catalog Coverage"
    T = NB.TEST
    win = T.loc[T[col].idxmax()]
    nice = {"Apriori": "Pola beli bersama", "Item-CF": "Kemiripan produk", "Hybrid": "Gabungan"}
    scen = {"General": "Umum", "Cluster-Based": "Per segmen"}
    interp(f"Pilihan terbaik: <b>{nice[win['Metode']]} ({scen[win['Skenario']]})</b>.", "🏆 Rekomendasi kami")
    t = T.assign(Cara=T["Metode"].map(nice), Pendekatan=T["Skenario"].map(scen), Nilai=T[col] * 100)
    label = "Skor ketepatan urutan (%)" if col == "NDCG@10" else "Produk katalog yang ikut direkomendasikan (%)"
    chart(px.bar(t, x="Cara", y="Nilai", color="Pendekatan", barmode="group", text_auto=".1f",
                 color_discrete_sequence=[ROSE, BLUE], labels={"Nilai": label}), 400, True)
    g, s = (T.set_index("Model").loc[f"{x} - Hybrid"] for x in ("General", "Cluster-Based"))
    kpi_row([("Ketepatan: umum", f"{g['Precision@10'] * 100:.1f}%", "item disarankan yang dibeli", ROSE),
             ("Ketepatan: per segmen", f"{s['Precision@10'] * 100:.1f}%", "item disarankan yang dibeli", BLUE),
             ("Jangkauan katalog", f"{g['Catalog Coverage'] * 100:.0f}% → {s['Catalog Coverage'] * 100:.0f}%", "umum ke per segmen", TEAL)])
    interp(["Ketepatan keduanya hampir sama; selisihnya belum terbukti signifikan secara statistik.",
            "Pendekatan per segmen memperkenalkan lebih banyak variasi produk.",
            "Saran: uji kedua cara pada sebagian pelanggan, lalu bandingkan penjualannya sebelum diterapkan penuh."], "Yang perlu klien ketahui")


dict(zip(PAGES, [page_home, page_insight, page_segment, page_basket, page_simulator, page_compare]))[page]()
