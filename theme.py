"""theme.py - tampilan dashboard: palet hangat semi-formal, kartu bergaris tipis, menu sidebar berkotak."""
import html
import zlib

import streamlit as st

ROSE, BLUE, TEAL = "#FF7AA2", "#6EC6F5", "#5FD3A8"
AMBER, VIOLET, INK, GREY = "#FFB547", "#B79CED", "#5B4B6B", "#8F7DA3"
COLORWAY = [ROSE, BLUE, TEAL, AMBER, VIOLET, "#FFA987", "#F78FB3", "#8ED1C6"]
ROLE_COLOR = {"hi": ROSE, "mid": BLUE, "lo": VIOLET}

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Fredoka:wght@400;500;600;700&family=Nunito:wght@400;600;700;800&display=swap');

html, body, [class*="css"], .stMarkdown, p, li, label, span { font-family: 'Nunito', sans-serif; }
h1, h2, h3, h4 { font-family: 'Fredoka', sans-serif !important; color: #5B4B6B; letter-spacing: .2px; }
.stApp {
  background-color: #FFF8F3;
  background-image: radial-gradient(#FFD9E3 1.6px, transparent 1.6px);
  background-size: 24px 24px;
  color: #5B4B6B;
}
#MainMenu, footer { visibility: hidden; }
.block-container { padding-top: 2.2rem; padding-bottom: 4rem; max-width: 1250px; }

/* ---------- Sidebar ---------- */
section[data-testid="stSidebar"] {
  background: linear-gradient(180deg, #FFE3EC 0%, #FFEFE0 55%, #E6F7F1 100%);
  border-right: 4px dashed #FFB6CB;
}
section[data-testid="stSidebar"] * { color: #5B4B6B; }
.brand { text-align:center; padding: 6px 0 10px 0; }
.brand .logo { font-size: 46px; display:inline-block; animation: bounce 2.4s infinite; }
.brand .t { font-family:'Fredoka',sans-serif; font-weight:700; font-size: 26px; color:#FF5C8A; line-height:1; }
.brand .s { font-size:12px; font-weight:700; color:#9a7fb0; letter-spacing:.8px; text-transform:uppercase; }
section[data-testid="stSidebar"] div[role="radiogroup"] { gap: 6px; }
section[data-testid="stSidebar"] div[role="radiogroup"] > label {
  background: #ffffffaa; border: 2.5px solid #FFD0DE; border-radius: 18px; padding: 8px 14px;
  transition: all .18s ease; width: 100%; cursor: pointer;
}
section[data-testid="stSidebar"] div[role="radiogroup"] > label:hover { transform: translateX(5px) rotate(-.6deg); background:#fff; border-color:#FF7AA2; }
section[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) {
  background: #FF7AA2; border-color:#FF7AA2; box-shadow: 4px 4px 0 #ffb3c8;
}
section[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) * { color:#fff !important; font-weight:800; }
section[data-testid="stSidebar"] div[role="radiogroup"] > label > div:first-child { display:none; }

/* ---------- Hero toko ---------- */
.shop { margin: 0 0 26px 0; filter: drop-shadow(8px 8px 0 #FFC7D8); }
.awning { height: 58px; border-radius: 22px 22px 0 0; position: relative;
  background: repeating-linear-gradient(90deg, #FF7AA2 0 44px, #FFF3F7 44px 88px); border: 4px solid #5B4B6B; border-bottom: 0; }
.awning:after { content:""; position:absolute; left:-4px; right:-4px; bottom:-22px; height:22px;
  background: radial-gradient(circle at 22px 0, #FF7AA2 21px, transparent 22px) 0 0/88px 22px repeat-x,
              radial-gradient(circle at 66px 0, #FFF3F7 21px, transparent 22px) 0 0/88px 22px repeat-x; }
.shop-body { background:#fff; border: 4px solid #5B4B6B; border-top:0; border-radius: 0 0 28px 28px;
  padding: 44px 36px 30px 36px; position: relative; overflow:hidden; }
.shop-body h1 { font-size: 54px; margin: 6px 0 4px 0; color:#FF5C8A; line-height:1.05; }
.shop-body .sub { font-size: 18px; font-weight:700; color:#7a6890; max-width: 760px; }
.shop-body .tag { display:inline-block; background:#FFD166; color:#5B4B6B; font-weight:800; font-size:13px; padding:5px 14px;
  border-radius:999px; border:2.5px solid #5B4B6B; transform: rotate(-2deg); }
.chips { margin-top: 16px; display:flex; flex-wrap:wrap; gap:8px; }
.chips span { background:#EAF8F2; border:2.5px solid #5FD3A8; color:#2f7d62; font-weight:800; font-size:13px; padding:4px 12px; border-radius:999px; }
.chips span:nth-child(2n) { background:#EAF5FD; border-color:#6EC6F5; color:#2d6f95; }
.chips span:nth-child(3n) { background:#F2ECFD; border-color:#B79CED; color:#6a4fb0; }
.float { position:absolute; font-size: 38px; animation: floaty 4s ease-in-out infinite; opacity:.95; }
.f1 { right: 60px; top: 22px; } .f2 { right: 150px; top: 90px; animation-delay:.6s; font-size:32px; }
.f3 { right: 40px; top: 130px; animation-delay:1.2s; font-size:44px; } .f4 { right: 230px; top: 28px; animation-delay:1.8s; font-size:30px; }
@keyframes floaty { 0%,100% { transform: translateY(0) rotate(-6deg);} 50% { transform: translateY(-14px) rotate(6deg);} }
@keyframes bounce { 0%,100% { transform: translateY(0);} 50% { transform: translateY(-7px);} }
@keyframes pop { 0% { transform: scale(.85); opacity:0;} 100% { transform: scale(1); opacity:1;} }

/* ---------- Section title ---------- */
.sec { display:flex; align-items:center; gap:14px; margin: 26px 0 10px 0; animation: pop .35s ease; }
.sec .em { width:52px; height:52px; border-radius: 18px; display:flex; align-items:center; justify-content:center; font-size:28px;
  background: var(--c, #FFD9E3); border:3px solid #5B4B6B; box-shadow: 3px 3px 0 #5B4B6B; transform: rotate(-4deg); }
.sec .tt { font-family:'Fredoka',sans-serif; font-weight:700; font-size: 28px; color:#5B4B6B; line-height:1.05; }
.sec .ss { font-size:14px; font-weight:600; color:#8f7da3; }

/* ---------- KPI sticker ---------- */
.kpi { background:#fff; border:3px solid var(--c); border-radius: 24px; padding: 14px 16px 12px 16px; position:relative;
  box-shadow: 6px 6px 0 var(--c); transition: transform .18s ease; height: 100%; margin-bottom: 10px; }
.kpi:hover { transform: translateY(-5px) rotate(-1.2deg); }
.kpi .kpi-e { position:absolute; right:12px; top:8px; font-size:30px; }
.kpi .kpi-l { font-size:12px; font-weight:800; letter-spacing:.7px; text-transform:uppercase; color:#8f7da3; }
.kpi .kpi-v { font-family:'Fredoka',sans-serif; font-size:32px; font-weight:700; color:#5B4B6B; line-height:1.15; }
.kpi .kpi-s { font-size:12px; font-weight:700; color: var(--c); filter: brightness(.82); }

/* ---------- Bubble / card ---------- */
.bubble { position:relative; background:#FFF6D6; border:3px solid #5B4B6B; border-radius: 22px; padding: 12px 18px; margin: 10px 0 18px 12px;
  font-weight:700; font-size:15px; box-shadow: 4px 4px 0 #FFD166; }
.bubble:before { content:""; position:absolute; left:-14px; top:18px; border-width: 9px 14px 9px 0; border-style: solid; border-color: transparent #5B4B6B transparent transparent; }
.bubble.mint { background:#E6F8F0; box-shadow: 4px 4px 0 #5FD3A8; }
.bubble.pink { background:#FFE8EF; box-shadow: 4px 4px 0 #FF7AA2; }
.bubble.lav { background:#F1EAFD; box-shadow: 4px 4px 0 #B79CED; }
.card { background:#fff; border:3px solid var(--c, #FFB6CB); border-radius:24px; padding:16px 18px; box-shadow: 5px 5px 0 var(--c, #FFB6CB);
  height:100%; margin-bottom: 12px; transition: transform .18s; }
.card:hover { transform: translateY(-4px); }
.card h4 { margin: 0 0 4px 0; font-size: 19px; }
.card p { margin: 0; font-size: 14px; font-weight:600; color:#6f5f84; }
.card .big { font-size: 40px; line-height:1; }
.step { text-align:center; }
.step .num { display:inline-block; background: var(--c); color:#fff; border-radius:50%; width:28px; height:28px; line-height:28px; font-weight:800; font-size:14px; border:2.5px solid #5B4B6B; margin-bottom:4px;}

/* ---------- Persona ---------- */
.persona { background:#fff; border:3px solid var(--c); border-radius:26px; padding: 18px; box-shadow: 6px 6px 0 var(--c); height:100%; margin-bottom: 12px; }
.persona .pe { font-size:44px; }
.persona .pn { font-family:'Fredoka',sans-serif; font-size:23px; font-weight:700; color:#5B4B6B; }
.persona .pf { font-size:12px; font-weight:800; color:var(--c); filter:brightness(.8); text-transform:uppercase; letter-spacing:.6px; }
.persona .pd { font-size:13px; font-weight:600; color:#7a6890; margin:6px 0 10px 0; }
.persona .row { display:flex; justify-content:space-between; font-size:14px; font-weight:700; border-top:2px dotted #eadcf0; padding:5px 0; }
.pill { display:inline-block; font-size:12px; font-weight:800; padding:3px 11px; border-radius:999px; border:2px solid #5B4B6B; background:var(--c); color:#fff; }

/* ---------- Rec grid ---------- */
.rec-grid { display:grid; grid-template-columns: repeat(auto-fill, minmax(215px, 1fr)); gap: 16px; margin: 8px 0 14px 0; }
.rec { position:relative; background:#fff; border:3px solid #5B4B6B; border-radius: 22px; padding: 14px 14px 12px 14px; box-shadow: 5px 5px 0 #FFB6CB;
  transition: transform .18s; animation: pop .35s ease; }
.rec:hover { transform: translateY(-6px) rotate(-1deg); box-shadow: 8px 8px 0 #FF7AA2; }
.rec.hit { background:#EAFBF3; box-shadow: 5px 5px 0 #5FD3A8; }
.rec .rk { position:absolute; left:-10px; top:-12px; background:#FFD166; border:3px solid #5B4B6B; border-radius: 12px 12px 12px 3px;
  font-family:'Fredoka',sans-serif; font-weight:700; padding:1px 10px; font-size:15px; transform: rotate(-6deg); }
.rec .re { font-size: 42px; text-align:center; margin: 4px 0 2px 0; }
.rec .rn { font-weight:800; font-size:13.5px; text-align:center; min-height: 40px; line-height:1.25; display:flex; align-items:center; justify-content:center; }
.rec .bar { height: 11px; background:#F5E9EE; border-radius:99px; border:2px solid #5B4B6B; overflow:hidden; margin: 8px 0 6px 0; }
.rec .bar span { display:block; height:100%; background: linear-gradient(90deg,#FF7AA2,#FFA987); border-radius:99px; }
.rec .meta { display:flex; flex-wrap:wrap; gap:5px; justify-content:center; font-size:11.5px; font-weight:800; }
.rec .meta .sc { color:#FF5C8A; }
.chip { padding:1px 8px; border-radius:99px; border:2px solid; font-size:11px; font-weight:800; }
.chip.cf { background:#F1EAFD; border-color:#B79CED; color:#6a4fb0; }
.chip.ap { background:#E6F8F0; border-color:#5FD3A8; color:#2f7d62; }
.hitbadge { position:absolute; right:-8px; top:-12px; background:#5FD3A8; color:#fff; border:3px solid #5B4B6B; border-radius:99px; font-size:11px; font-weight:800; padding:2px 10px; transform: rotate(6deg); }

.verdict { background: linear-gradient(135deg,#FFE8EF,#FFF6D6); border:3px solid #5B4B6B; border-radius: 26px; padding: 20px 24px; box-shadow: 7px 7px 0 #FF7AA2; margin: 10px 0 18px 0; }
.verdict h3 { margin-top:0; }

/* ---------- Tabs, buttons, inputs ---------- */
div[data-baseweb="tab-list"] { gap: 8px; border-bottom: 0 !important; flex-wrap: wrap; }
button[role="tab"] { background:#fff !important; border:3px solid #FFC1D3 !important; border-radius: 99px !important; padding: 6px 18px !important; font-weight:800 !important; color:#8f7da3 !important; }
button[role="tab"][aria-selected="true"] { background:#FF7AA2 !important; border-color:#5B4B6B !important; color:#fff !important; box-shadow: 3px 3px 0 #5B4B6B; }
div[data-baseweb="tab-highlight"], div[data-baseweb="tab-border"] { display:none !important; }
.stButton > button, .stDownloadButton > button { background:#FF7AA2; color:#fff; border:3px solid #5B4B6B; border-radius: 99px; font-weight:800; box-shadow: 3px 3px 0 #5B4B6B; transition: all .15s; }
.stButton > button:hover, .stDownloadButton > button:hover { transform: translate(-2px,-2px); box-shadow: 5px 5px 0 #5B4B6B; background:#ff5c8a; color:#fff; border-color:#5B4B6B; }
div[data-testid="stExpander"] { border:3px solid #FFC1D3; border-radius: 20px; background:#ffffffcc; }
div[data-testid="stDataFrame"] { border: 3px solid #FFC1D3; border-radius: 16px; overflow:hidden; }
div[data-testid="stPlotlyChart"] { background:#ffffffd9; border:3px solid #FFD0DE; border-radius: 22px; padding: 6px; }
.stAlert { border-radius: 18px; }
hr { border-top: 3px dotted #FFC1D3 !important; }
.footer { text-align:center; font-weight:700; color:#9a7fb0; font-size:13px; margin-top:40px; }
.hero { background:#fff; border:4px solid #5B4B6B; border-radius:28px; overflow:hidden; box-shadow:8px 8px 0 #FFC7D8; margin-bottom:26px; }
.hero .stripe { height:46px; background:repeating-linear-gradient(90deg,#FF7AA2 0 44px,#FFF3F7 44px 88px); border-bottom:4px solid #5B4B6B; }
.hero .body { padding:24px 32px; } .hero h1 { font-size:44px; color:#FF5C8A; margin:4px 0; }
.hero .meta { font-weight:800; font-size:13px; } .hero .sub { font-size:16px; line-height:1.6; }
.hero .tag { display:inline-block; background:#FFD166; border:2.5px solid #5B4B6B; border-radius:99px; padding:4px 16px; font-weight:800; transform:rotate(-1.5deg); margin:4px 0 10px; }
.hero .st { float:right; font-size:42px; margin-left:12px; animation:floaty 4s ease-in-out infinite; }
.interp { background:#FFF6D6; border:3px solid #5B4B6B; border-radius:22px; padding:14px 20px; margin:10px 0 18px; box-shadow:5px 5px 0 #FFD166; }
.interp .h { font-family:'Fredoka',sans-serif; font-weight:700; font-size:16px; margin-bottom:4px; }
.interp p,.interp li { font-size:14.5px; line-height:1.65; } .interp.warn { background:#FFE8EF; box-shadow:5px 5px 0 #FF7AA2; }
.navlabel { font-family:'Fredoka',sans-serif; font-weight:700; margin-bottom:6px; }
section[data-testid="stSidebar"] .stButton > button { width:100%; justify-content:flex-start; background:#fff; color:#5B4B6B; border:3px solid #FFB6CB; border-radius:18px; box-shadow:4px 4px 0 #FFC7D8; }
section[data-testid="stSidebar"] .stButton > button:hover { background:#FFF3F7; color:#5B4B6B; }
section[data-testid="stSidebar"] [class*="st-key-navon"] button { background:#FF7AA2; border-color:#5B4B6B; box-shadow:4px 4px 0 #5B4B6B; }
section[data-testid="stSidebar"] [class*="st-key-navon"] button * { color:#fff !important; }
[data-testid="stIconMaterial"] { font-family:'Material Symbols Rounded' !important; }
</style>
"""

EMOJI_RULES = [
    ("HEART", "💖"), ("LOVE", "💕"), ("CAKE", "🍰"), ("CUPCAKE", "🧁"), ("BAG", "👜"), ("LIGHT", "💡"), ("CANDLE", "🕯️"),
    ("T-LIGHT", "🕯️"), ("MUG", "☕"), ("CUP", "☕"), ("TEA", "🫖"), ("DOLL", "🧸"), ("TEDDY", "🧸"), ("BOX", "🎁"),
    ("CARD", "💌"), ("BOTTLE", "🍼"), ("FLOWER", "🌸"), ("BIRD", "🐦"), ("BUNTING", "🎏"), ("CLOCK", "⏰"),
    ("FRAME", "🖼️"), ("LUNCH", "🍱"), ("BOWL", "🥣"), ("PLATE", "🍽️"), ("NOTEBOOK", "📓"), ("PENCIL", "✏️"),
    ("PEN", "🖊️"), ("STAR", "⭐"), ("CHRISTMAS", "🎄"), ("SNOW", "❄️"), ("EASTER", "🐣"), ("HERB", "🌿"),
    ("GARDEN", "🌷"), ("PAPER", "📜"), ("RIBBON", "🎀"), ("BELL", "🔔"), ("JAR", "🫙"), ("TIN", "🥫"),
    ("SPACEBOY", "🚀"), ("DINOSAUR", "🦖"), ("CAT", "🐱"), ("DOG", "🐶"), ("BUTTERFLY", "🦋"), ("MIRROR", "🪞"),
    ("GLASS", "🥂"), ("SOAP", "🧼"), ("BASKET", "🧺"), ("UMBRELLA", "☂️"), ("KEY", "🔑"), ("LANTERN", "🏮"),
    ("TRAY", "🍽️"), ("APRON", "👩‍🍳"), ("SIGN", "🪧"), ("BAKING", "🥧"), ("SPOON", "🥄"), ("TOY", "🧩"),
]
_POOL = ["🛍️", "🎀", "🧁", "🍭", "🌈", "🪅", "✨", "🍬", "🎈", "🧶"]


def emoji_for(name: str) -> str:
    up = str(name).upper()
    for key, em in EMOJI_RULES:
        if key in up:
            return em
    return _POOL[zlib.crc32(up.encode()) % len(_POOL)]


def esc(s) -> str:
    return html.escape(str(s))


def H(s: str) -> str:
    """Rapikan HTML satu baris agar tidak dianggap code-block oleh markdown."""
    return "".join(line.strip() for line in s.splitlines())


def idn(x, d=0) -> str:
    """Format angka gaya Indonesia: 1.234,56"""
    try:
        s = f"{x:,.{d}f}"
    except (TypeError, ValueError):
        return str(x)
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


def pc(x, d=1) -> str:
    return f"{idn(x, d)}%"


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


def section(title, sub=""):
    keys = {"Insight": "📊", "Pola": "🛒", "Simulator": "✨", "Perbandingan": "🏆", "Latar": "🎯", "Pertanyaan": "❓", "Tahapan": "🪜", "Panduan": "🗺️", "Tim": "👩‍💻", "Data": "🧹", "Pembagian": "✂️",
            "Eksplorasi": "📊", "Segmentasi": "👥", "Association": "🔗", "Sistem": "🎁", "Evaluasi": "🏆", "Kesimpulan": "📝"}
    em = next((v for k, v in keys.items() if title.startswith(k)), "🎀")
    st.markdown(H(f'<div class="sec"><div class="em">{em}</div><div><div class="tt">{title}</div><div class="ss">{sub}</div></div></div>'), unsafe_allow_html=True)


def kpi_html(label, value, sub="", color=ROSE):
    return H(f'<div class="kpi" style="--c:{color}"><div class="kpi-l">{label}</div>'
             f'<div class="kpi-v">{value}</div><div class="kpi-s">{sub}</div></div>')


def kpi_row(items):
    """items: (label, value, sub, color)"""
    cols = st.columns(len(items))
    for col, it in zip(cols, items):
        col.markdown(kpi_html(*it), unsafe_allow_html=True)


def interp(content, title="Interpretasi", warn=False):
    """content: string atau daftar string (ditampilkan sebagai poin)."""
    if isinstance(content, (list, tuple)):
        body = "<ul>" + "".join(f"<li>{c}</li>" for c in content) + "</ul>"
    else:
        body = f"<p>{content}</p>"
    st.markdown(f'<div class="interp {"warn" if warn else ""}"><div class="h">💡 {title}</div>{body}</div>', unsafe_allow_html=True)


def style_fig(fig, h=380, legend=True):
    fig.update_layout(
        height=h, margin=dict(l=12, r=12, t=52, b=12), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(255,255,255,0)",
        font=dict(family="Nunito, sans-serif", color=INK, size=13), colorway=COLORWAY,
        title_font=dict(family="Fredoka, sans-serif", size=16, color=INK), showlegend=legend,
        legend=dict(bgcolor="rgba(255,255,255,.8)", bordercolor="#E5D9D3", borderwidth=1),
        hoverlabel=dict(font_family="Nunito", bgcolor="#fff"),
    )
    fig.update_xaxes(gridcolor="#F1E8E3", zeroline=False, linecolor="#E2D6D0")
    fig.update_yaxes(gridcolor="#F1E8E3", zeroline=False, linecolor="#E2D6D0")
    return fig


def rec_cards(df, hits=None, badge="Dibeli pada periode testing", max_name=70):
    """Kartu rekomendasi. df kolom: Produk, Skor, Skor_CF, Skor_Apriori."""
    hits = hits or set()
    cards = []
    for rank, row in enumerate(df.to_dict("records"), 1):
        name = row["Produk"]
        short = name if len(name) <= max_name else name[: max_name - 1] + "…"
        is_hit = name in hits
        chips = ""
        if row.get("Skor_CF", 0) > 0:
            chips += '<span class="chip cf">Item-CF</span>'
        if row.get("Skor_Apriori", 0) > 0:
            chips += '<span class="chip ap">Apriori</span>'
        pct = int(round(min(max(row["Skor"], 0), 1) * 100))
        badge_html = f'<div class="hitbadge">{badge}</div>' if is_hit else ""
        cards.append(
            f'<div class="rec {"hit" if is_hit else ""}"><span class="rk">#{rank}</span><div class="re">{emoji_for(name)}</div>'
            f'<div class="rn" title="{esc(name)}">{esc(short)}</div>'
            f'<div class="bar"><span style="width:{pct}%"></span></div>'
            f'<div class="meta"><span>Skor {row["Skor"]:.3f}</span>{chips}</div>{badge_html}</div>')
    st.markdown(f'<div class="rec-grid">{"".join(cards)}</div>', unsafe_allow_html=True)
