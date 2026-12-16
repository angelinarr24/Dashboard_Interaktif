"""
engine.py - Logika data & model untuk dashboard Sistem Rekomendasi Belanja (Kelompok 13)
(Final Project DMV Kelompok 13)

Seluruh langkah mengikuti notebook:
cleaning -> RFM -> K-Means -> split kronologis -> basket -> Apriori (global & cluster)
-> Item-based CF -> Hybrid -> ground truth / metrik evaluasi.
File ini TIDAK bergantung pada Streamlit sehingga mudah diuji.
"""
from __future__ import annotations

import inspect

import io
import os
import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

DEFAULT_URL = "https://docs.google.com/spreadsheets/d/1DKmDjt12cAGP77vyPaggTdgz_cbexMv9/export?format=xlsx"
VAL_START = "2011-09-01"
TEST_START = "2011-11-01"
K_ATAS = 10

NON_PRODUCT_NAMES = [
    '20713 wrongly marked',
    '?',
    '? sold as sets?',
    '??',
    '?? missing',
    '???',
    '????damages????',
    '????missing',
    '???lost',
    '???missing',
    '?display?',
    '?lost',
    '?missing',
    '?sold as sets?',
    'AMAZON',
    'AMAZON FEE',
    'Adjustment',
    'Amazon',
    'Amazon Adjustment',
    'Amazon sold sets',
    'Bank Charges',
    'Breakages',
    'CARRIAGE',
    'CHECK',
    'DOTCOM POSTAGE',
    'Damages',
    'Damages/samples',
    'Dotcom sales',
    'FOUND',
    'Found',
    'Found by jackie',
    'Found in w/hse',
    'Had been put aside.',
    'Manual',
    'Missing',
    'Next Day Carriage',
    'OOPS ! adjustment',
    'POSTAGE',
    'Printing smudges/thrown away',
    'POSSIBLE DAMAGES OR LOST?',
    'Thrown away-rusty',
    'Thrown away.',
    'Water damaged',
    'Wet pallet-thrown away',
    'adjustment',
    'amazon',
    'amazon adjust',
    'amazon sales',
    'check',
    'check?',
    'code mix up? 84930',
    'damages',
    'damages wax',
    'damages/credits from ASOS.',
    'damages/display',
    'damages/dotcom?',
    'damages/showroom etc',
    'damages?',
    'dotcom adjust',
    'dotcom sales',
    'found',
    'found box',
    'found some more on shelf',
    'had been put aside',
    'incorrectly made-thrown away.',
    'lost',
    'lost??',
    'missing',
    'missing?',
    'mouldy, thrown away.',
    'printing smudges/thrown away',
    're-adjustment',
    'reverse 21/5/10 adjustment',
    'reverse previous adjustment',
    'rusty thrown away',
    'samples/damages',
    'showroom',
    'sold as set by dotcom',
    'sold as set on dotcom',
    'sold as set on dotcom and amazon',
    'sold as set/6 by dotcom',
    'sold in set?',
    'sold with wrong barcode',
    'stock check',
    'temp adjustment',
    'thrown away',
    "thrown away-can't sell",
    "thrown away-can't sell.",
    'water damage',
    'water damaged',
    'wet?',
    'wrong barcode',
    'wrong barcode (22467)',
    'wrong code?',
    'wrongly marked',
    'wrongly marked 23343',
    'wrongly marked carton 22804',
    'wrongly marked. 23343 in box',
    'wrongly sold as sets',
    'historic computer difference?....se',
    'lost in space',
]

COLUMN_ALIASES = {
    "billno": "BillNo", "invoiceno": "BillNo", "invoice": "BillNo",
    "itemname": "Itemname", "description": "Itemname", "item": "Itemname",
    "quantity": "Quantity", "qty": "Quantity",
    "date": "Date", "invoicedate": "Date",
    "price": "Price", "unitprice": "Price",
    "customerid": "CustomerID", "customer id": "CustomerID",
    "country": "Country",
}
REQUIRED = ["BillNo", "Itemname", "Quantity", "Date", "Price", "CustomerID", "Country"]


# ----------------------------------------------------------------------------
# 1. Load data
# ----------------------------------------------------------------------------
def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    rename = {}
    for c in df.columns:
        key = str(c).strip().lower()
        if key in COLUMN_ALIASES and COLUMN_ALIASES[key] not in df.columns:
            rename[c] = COLUMN_ALIASES[key]
    df = df.rename(columns=rename)
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError(
            "Kolom wajib tidak ditemukan: " + ", ".join(missing)
            + ". Kolom yang dibutuhkan: " + ", ".join(REQUIRED)
        )
    return df[REQUIRED].copy()


def load_dataframe(kind: str, url: str = DEFAULT_URL, content: bytes | None = None,
                   name: str = "", local_path: str = "") -> pd.DataFrame:
    if kind == "upload":
        if content is None:
            raise ValueError("Belum ada file yang diunggah.")
        if name.lower().endswith((".csv", ".txt")):
            df = pd.read_csv(io.BytesIO(content))
        else:
            df = pd.read_excel(io.BytesIO(content))
    elif kind == "local":
        if not local_path or not os.path.exists(local_path):
            raise FileNotFoundError("File lokal tidak ditemukan.")
        if local_path.lower().endswith(".csv"):
            df = pd.read_csv(local_path)
        else:
            df = pd.read_excel(local_path)
    else:
        df = pd.read_excel(url)
    return normalize_columns(df)


# ----------------------------------------------------------------------------
# 2. Helper basket & mining
# ----------------------------------------------------------------------------
def basket_csr(df: pd.DataFrame):
    """Matriks basket biner (invoice x produk), kolom produk terurut alfabet."""
    pairs = df[["BillNo", "Itemname"]].drop_duplicates()
    b_codes, b_uni = pd.factorize(pairs["BillNo"])
    i_codes, i_uni = pd.factorize(pairs["Itemname"], sort=True)
    m = csr_matrix(
        (np.ones(len(pairs), dtype=bool), (b_codes, i_codes)),
        shape=(len(b_uni), len(i_uni)),
    )
    return m, [str(x) for x in i_uni]


def itemset_ke_teks(itemset) -> str:
    return " + ".join(sorted(str(i) for i in itemset))


RULE_COLS = ["Antecedent", "Consequent", "Aturan", "support", "confidence", "lift",
             "leverage", "conviction", "Jumlah_Transaksi", "antecedents", "consequents"]


def mine_rules(basket, items, min_support=0.01, min_conf=0.30, max_len=3, algo="apriori"):
    """Menjalankan Apriori (atau FP-Growth, hasil itemset sama) + association rules lift > 1."""
    from mlxtend.frequent_patterns import apriori, fpgrowth, association_rules

    empty_rules = pd.DataFrame(columns=RULE_COLS)
    if basket is None or basket.shape[0] == 0:
        return pd.DataFrame(columns=["support", "itemsets"]), empty_rules

    df = pd.DataFrame.sparse.from_spmatrix(basket, columns=items)
    kw = dict(min_support=min_support, use_colnames=True, max_len=max_len)
    if algo == "fpgrowth":
        fi = fpgrowth(df, **kw)
    else:
        fi = apriori(df, low_memory=True, **kw)
    if fi.empty or not (fi["itemsets"].map(len) >= 2).any():
        return fi, empty_rules

    params = inspect.signature(association_rules).parameters
    akw = dict(metric="confidence", min_threshold=min_conf)
    if "num_itemsets" in params:
        akw["num_itemsets"] = basket.shape[0]
    rules = association_rules(fi, **akw)
    rules = rules[rules["lift"] > 1].copy()
    if rules.empty:
        return fi, empty_rules

    rules["Antecedent"] = rules["antecedents"].apply(itemset_ke_teks)
    rules["Consequent"] = rules["consequents"].apply(itemset_ke_teks)
    rules["Aturan"] = rules["Antecedent"] + " → " + rules["Consequent"]
    rules["Jumlah_Transaksi"] = (rules["support"] * basket.shape[0]).round().astype(int)
    rules = rules.sort_values(["lift", "confidence", "support"], ascending=False).reset_index(drop=True)
    for c in RULE_COLS:
        if c not in rules.columns:
            rules[c] = np.nan
    return fi, rules[RULE_COLS]


def rules_to_list(rules: pd.DataFrame):
    if rules is None or rules.empty:
        return []
    return [
        (frozenset(a), frozenset(c), float(cf), float(lf), float(sp), txt)
        for a, c, cf, lf, sp, txt in zip(
            rules["antecedents"], rules["consequents"], rules["confidence"],
            rules["lift"], rules["support"], rules["Aturan"])
    ]


def rule_keys(rules: pd.DataFrame):
    if rules is None or rules.empty:
        return set()
    return {(tuple(sorted(a)), tuple(sorted(c))) for a, c in zip(rules["antecedents"], rules["consequents"])}


# ----------------------------------------------------------------------------
# 3. Pipeline utama
# ----------------------------------------------------------------------------
def name_clusters(profile: pd.DataFrame) -> dict:
    """Penamaan cluster berdasarkan rata-rata RFM (interpretasi, bukan label K-Means)."""
    ids = list(profile.index)
    hi = profile["Monetary"].idxmax()
    lo = profile["Recency"].idxmax()
    roles = {}
    for c in ids:
        roles[c] = "mid"
    roles[hi] = "hi"
    if lo != hi:
        roles[lo] = "lo"
    return roles


ROLE_INFO = {
    "hi": dict(emoji="👑", nama="Pelanggan Premium", formal="High-Value / Active Customers",
               desc="Pelanggan aktif: paling baru bertransaksi, paling sering membeli, dan total belanja terbesar."),
    "mid": dict(emoji="🛍️", nama="Pelanggan Reguler", formal="Moderate / Occasional Customers",
                desc="Pelanggan yang masih cukup aktif, dengan frekuensi dan nilai belanja lebih rendah dari segmen bernilai tinggi."),
    "lo": dict(emoji="💤", nama="Pelanggan Tidak Aktif", formal="Inactive / Low-Value Customers",
               desc="Pelanggan yang sudah lama tidak bertransaksi, jarang membeli, dan bernilai belanja rendah."),
}

# Angka hasil notebook, dipakai untuk verifikasi silang pada halaman Data
EXPECTED = {
    "rows": 512501, "invoices": 19440, "products": 4027, "customers": 4293, "countries": 30,
    "silhouette_k3": 0.4155, "cluster_sizes": {0: 981, 1: 1314, 2: 1998},
    "inv_train": 11143, "inv_val": 3547, "inv_test": 3352, "catalog": 3500,
    "gt_val": 1395, "gt_test": 1274,
    "rules_global": 887, "rules_cluster": {0: 225, 1: 1276, 2: 524},
}


def prepare(raw: pd.DataFrame, val_start=VAL_START, test_start=TEST_START, progress=None) -> dict:
    def say(msg):
        if progress:
            progress(msg)

    D: dict = {}
    say("Membersihkan data...")
    raw = raw.copy()
    raw["Date"] = pd.to_datetime(raw["Date"], errors="coerce")
    raw["CustomerID"] = pd.to_numeric(raw["CustomerID"], errors="coerce")
    raw["Quantity"] = pd.to_numeric(raw["Quantity"], errors="coerce")
    raw["Price"] = pd.to_numeric(raw["Price"], errors="coerce")

    n_raw = len(raw)
    D["raw_stats"] = {
        "rows": n_raw,
        "missing_item": int(raw["Itemname"].isna().sum()),
        "missing_cust": int(raw["CustomerID"].isna().sum()),
        "dups": int(raw.duplicated().sum()),
        "zero_price": int((raw["Price"] == 0).sum()),
        "neg_qty": int((raw["Quantity"] < 0).sum()),
        "date_min": raw["Date"].min(), "date_max": raw["Date"].max(),
        "countries": int(raw["Country"].nunique()),
    }
    nonprod_mask = raw["Itemname"].isin(NON_PRODUCT_NAMES)
    D["nonprod_found"] = (raw[nonprod_mask].groupby("Itemname").size()
                          .sort_values(ascending=False).rename("Jumlah_Baris").reset_index())

    d1 = raw.drop_duplicates()
    d2 = d1.dropna(subset=["Itemname"])
    d3 = d2[d2["Quantity"] > 0]
    d4 = d3[~d3["Itemname"].isin(NON_PRODUCT_NAMES)]
    d5 = d4[d4["Price"] >= 0].copy()
    D["funnel"] = [
        ("Data mentah", n_raw),
        ("Hapus duplikat identik", len(d1)),
        ("Hapus Itemname kosong", len(d2)),
        ("Hapus Quantity ≤ 0 (retur)", len(d3)),
        ("Hapus item non-produk", len(d4)),
        ("Hapus harga negatif", len(d5)),
    ]
    df = d5
    df["Itemname"] = df["Itemname"].astype(str)
    df["LineTotal"] = df["Quantity"] * df["Price"]
    df = df.reset_index(drop=True)
    D["df_clean"] = df
    del raw, d1, d2, d3, d4

    say("Menghitung ringkasan EDA...")
    D["summary"] = {
        "rows": len(df), "invoices": df["BillNo"].nunique(),
        "products": df["Itemname"].nunique(), "customers": int(df["CustomerID"].nunique()),
        "countries": df["Country"].nunique(), "missing_cust_pct": round(df["CustomerID"].isna().mean() * 100, 2),
        "revenue": float(df["LineTotal"].sum()),
        "date_min": df["Date"].min(), "date_max": df["Date"].max(),
    }
    bs = df.groupby("BillNo").agg(
        Jumlah_Item=("Itemname", "count"), Jumlah_Produk=("Itemname", "nunique"),
        Total_Quantity=("Quantity", "sum"), Total_Transaksi=("LineTotal", "sum"))
    D["basket_summary"] = bs
    month = df["Date"].dt.to_period("M").astype(str)
    monthly = df.assign(Bulan=month).groupby("Bulan").agg(
        Jumlah_Transaksi=("BillNo", "nunique"), Total_Quantity=("Quantity", "sum"),
        Total_Penjualan=("LineTotal", "sum"), Pelanggan=("CustomerID", "nunique")).reset_index()
    D["monthly"] = monthly
    D["top_products"] = df.groupby("Itemname").agg(
        Frekuensi=("BillNo", "nunique"), Total_Quantity=("Quantity", "sum"),
        Total_Penjualan=("LineTotal", "sum")).sort_values("Frekuensi", ascending=False).reset_index()
    D["country"] = df.groupby("Country").agg(
        Invoice=("BillNo", "nunique"), Pelanggan=("CustomerID", "nunique"),
        Penjualan=("LineTotal", "sum")).sort_values("Penjualan", ascending=False).reset_index()
    inv_time = df.drop_duplicates("BillNo")[["BillNo", "Date"]]
    D["has_hour"] = inv_time["Date"].dt.hour.nunique() > 1
    D["dow_hour"] = (inv_time.assign(Hari=inv_time["Date"].dt.dayofweek, Jam=inv_time["Date"].dt.hour)
                     .groupby(["Hari", "Jam"]).size().rename("Invoice").reset_index())

    # ---------------- RFM ----------------
    say("Segmentasi pelanggan (RFM + K-Means)...")
    dfc = df.dropna(subset=["CustomerID"]).copy()
    dfc["CustomerID"] = dfc["CustomerID"].astype("int64")
    ref = dfc["Date"].max() + pd.Timedelta(days=1)
    g = dfc.groupby("CustomerID").agg(last=("Date", "max"), Frequency=("BillNo", "nunique"),
                                      Monetary=("LineTotal", "sum"))
    rfm = pd.DataFrame({
        "CustomerID": g.index, "Recency": (ref - g["last"]).dt.days.values,
        "Frequency": g["Frequency"].values, "Monetary": g["Monetary"].values}).reset_index(drop=True)
    rfm_model = rfm[["Recency", "Frequency", "Monetary"]].copy()
    D["rfm_skew"] = rfm_model.skew()
    rfm_model["Frequency"] = np.log1p(rfm_model["Frequency"])
    rfm_model["Monetary"] = np.log1p(rfm_model["Monetary"].clip(lower=0))
    scaled = StandardScaler().fit_transform(rfm_model)
    ks, inertia, sil = [], [], []
    for k in range(2, 11):
        km = KMeans(n_clusters=k, random_state=42, n_init=10).fit(scaled)
        ks.append(k); inertia.append(km.inertia_); sil.append(silhouette_score(scaled, km.labels_))
    D["k_table"] = pd.DataFrame({"K": ks, "Inertia": inertia, "Silhouette Score": sil})
    km = KMeans(n_clusters=3, random_state=42, n_init=10).fit(scaled)
    rfm["Cluster"] = km.labels_
    # Penomoran cluster diseragamkan dengan notebook: 0 = tidak aktif, 1 = bernilai tinggi, 2 = menengah
    roles_raw = name_clusters(rfm.groupby("Cluster").agg(Recency=("Recency", "mean"), Monetary=("Monetary", "mean")))
    order = {"lo": 0, "hi": 1, "mid": 2}
    if sorted(roles_raw.values()) == ["hi", "lo", "mid"]:
        rfm["Cluster"] = rfm["Cluster"].map({c: order[r] for c, r in roles_raw.items()})
    D["rfm"] = rfm
    D["rfm_log"] = rfm_model.assign(Cluster=rfm["Cluster"].values, CustomerID=rfm["CustomerID"].values)
    D["rfm_scaled"] = pd.DataFrame(scaled, columns=["Recency", "Frequency", "Monetary"]).assign(Cluster=rfm["Cluster"].values)
    D["zmeans"] = D["rfm_scaled"].groupby("Cluster").mean()
    prof = rfm.groupby("Cluster").agg(
        Jumlah_Customer=("CustomerID", "count"), Recency=("Recency", "mean"),
        Frequency=("Frequency", "mean"), Monetary=("Monetary", "mean")).round(2)
    prof["Persentase"] = (prof["Jumlah_Customer"] / len(rfm) * 100).round(2)
    D["cluster_profile"] = prof
    D["roles"] = name_clusters(prof)

    pca = PCA(n_components=2, random_state=42)
    comp = pca.fit_transform(scaled)
    D["pca"] = pd.DataFrame({"CustomerID": rfm["CustomerID"].values, "Cluster": rfm["Cluster"].values,
                             "PC1": comp[:, 0], "PC2": comp[:, 1]})
    D["pca_var"] = pca.explained_variance_ratio_
    D["pca_load"] = pd.DataFrame(pca.components_.T, index=["Recency", "Frequency", "Monetary"], columns=["PC1", "PC2"])

    say("Menghitung perilaku belanja per segmen...")
    dfc["Cluster"] = dfc["CustomerID"].map(rfm.set_index("CustomerID")["Cluster"]).astype(int)
    dfc["Bulan"] = dfc["Date"].dt.to_period("M").astype(str)
    seg = dfc.groupby("Cluster").agg(
        Pelanggan=("CustomerID", "nunique"), Invoice=("BillNo", "nunique"), Penjualan=("LineTotal", "sum"),
        Kuantitas=("Quantity", "sum"), Produk_Unik=("Itemname", "nunique"))
    seg["Pct_Pelanggan"] = seg["Pelanggan"] / seg["Pelanggan"].sum() * 100
    seg["Pct_Penjualan"] = seg["Penjualan"] / seg["Penjualan"].sum() * 100
    seg["Penjualan_per_Pelanggan"] = seg["Penjualan"] / seg["Pelanggan"]
    seg["Nilai_per_Invoice"] = seg["Penjualan"] / seg["Invoice"]
    seg["Invoice_per_Pelanggan"] = seg["Invoice"] / seg["Pelanggan"]
    D["seg_summary"] = seg
    sp = dfc.groupby(["Cluster", "Itemname"]).agg(
        Invoice=("BillNo", "nunique"), Kuantitas=("Quantity", "sum"), Penjualan=("LineTotal", "sum")).reset_index()
    D["seg_products"] = (sp.sort_values(["Cluster", "Invoice"], ascending=[True, False])
                         .groupby("Cluster").head(30).reset_index(drop=True))
    D["seg_country"] = dfc.groupby(["Cluster", "Country"]).agg(
        Pelanggan=("CustomerID", "nunique"), Penjualan=("LineTotal", "sum")).reset_index()
    D["seg_monthly"] = dfc.groupby(["Cluster", "Bulan"]).agg(
        Penjualan=("LineTotal", "sum"), Invoice=("BillNo", "nunique"), Pelanggan=("CustomerID", "nunique")).reset_index()

    # ---------------- Split & matriks ----------------
    say("Membagi data training / validation / testing...")
    cust_cluster = rfm[["CustomerID", "Cluster"]]
    mba = dfc.drop(columns=["Cluster", "Bulan"]).merge(cust_cluster, on="CustomerID", how="inner")
    mba["Cluster"] = mba["Cluster"].astype(int)
    vs, ts = pd.Timestamp(val_start), pd.Timestamp(test_start)
    train_all = df[df["Date"] < vs]
    train = mba[mba["Date"] < vs]
    val = mba[(mba["Date"] >= vs) & (mba["Date"] < ts)]
    test = mba[mba["Date"] >= ts]
    D["split"] = pd.DataFrame([
        {"Subset": "Training (seluruh transaksi)", "Baris": len(train_all), "Invoice": train_all["BillNo"].nunique(), "Pelanggan": train_all["CustomerID"].nunique()},
        {"Subset": "Training (CustomerID ada)", "Baris": len(train), "Invoice": train["BillNo"].nunique(), "Pelanggan": train["CustomerID"].nunique()},
        {"Subset": "Validation", "Baris": len(val), "Invoice": val["BillNo"].nunique(), "Pelanggan": val["CustomerID"].nunique()},
        {"Subset": "Testing", "Baris": len(test), "Invoice": test["BillNo"].nunique(), "Pelanggan": test["CustomerID"].nunique()},
    ])
    D["split_dates"] = (vs, ts)
    D["mba_train"] = train
    del train_all

    say("Membentuk basket belanja...")
    b_glob, items_glob = basket_csr(train)
    D["basket_global"] = (b_glob, items_glob)
    D["basket_cluster"] = {int(c): basket_csr(train[train["Cluster"] == c]) for c in sorted(train["Cluster"].unique())}

    say("Menyiapkan matriks pelanggan-produk (Item-CF)...")
    pairs = train[["CustomerID", "Itemname"]].drop_duplicates()
    customers = sorted(pairs["CustomerID"].unique())
    items = sorted(pairs["Itemname"].unique())
    cidx = {c: i for i, c in enumerate(customers)}
    iidx = {p: i for i, p in enumerate(items)}
    M = csr_matrix((np.ones(len(pairs), dtype=np.float32),
                    (pairs["CustomerID"].map(cidx).to_numpy(), pairs["Itemname"].map(iidx).to_numpy())),
                   shape=(len(customers), len(items)), dtype=np.float32)
    D.update(customers=customers, items=items, cust_idx=cidx, item_idx=iidx, M=M, Mt=M.T.tocsr(),
             n_all=np.sqrt(np.asarray(M.sum(axis=0)).ravel()).astype(np.float32))
    cust_cluster_map = train.groupby("CustomerID")["Cluster"].first().astype(int).to_dict()
    D["cust_cluster"] = cust_cluster_map
    Mc, Mct, nc = {}, {}, {}
    for c in sorted(set(cust_cluster_map.values())):
        rows = np.array([cidx[x] for x in customers if cust_cluster_map[x] == c], dtype=int)
        m = M[rows, :]
        Mc[c], Mct[c] = m, m.T.tocsr()
        nc[c] = np.sqrt(np.asarray(m.sum(axis=0)).ravel()).astype(np.float32)
    D.update(Mc=Mc, Mct=Mct, nc=nc)
    D["history"] = train.groupby("CustomerID")["Itemname"].agg(lambda x: set(x)).to_dict()
    D["item_pop"] = train.groupby("Itemname")["BillNo"].nunique().sort_values(ascending=False)

    cs = train.groupby("CustomerID").agg(
        Invoice_Training=("BillNo", "nunique"), Produk_Unik=("Itemname", "nunique"),
        Belanja_Training=("LineTotal", "sum"), Terakhir=("Date", "max")).reset_index()
    cs = cs.merge(rfm, on="CustomerID", how="left").sort_values("Invoice_Training", ascending=False).reset_index(drop=True)
    D["cust_summary"] = cs

    say("Menyusun ground truth validation & testing...")
    catalog = set(items)

    def ground_truth(fut):
        gt = {}
        for cid, grp in fut.groupby("CustomerID"):
            if cid not in D["history"]:
                continue
            rel = (set(grp["Itemname"].unique()) - D["history"][cid]) & catalog
            if rel:
                gt[int(cid)] = rel
        return gt

    D["gt_val"], D["gt_test"] = ground_truth(val), ground_truth(test)
    D["key"] = f"{n_raw}-{len(df)}-{df['LineTotal'].sum():.2f}"
    say("Selesai!")
    return D


# ----------------------------------------------------------------------------
# 4. Rules (global + per cluster)
# ----------------------------------------------------------------------------
def mine_all(D, min_support, min_conf, max_len, algo):
    R = {"global": None, "clusters": {}, "fi_global": None, "fi_clusters": {}}
    b, it = D["basket_global"]
    R["fi_global"], R["global"] = mine_rules(b, it, min_support, min_conf, max_len, algo)
    for c, (b, it) in D["basket_cluster"].items():
        fi, ru = mine_rules(b, it, min_support, min_conf, max_len, algo)
        R["fi_clusters"][c], R["clusters"][c] = fi, ru
    R["lists"] = {"global": rules_to_list(R["global"]), **{c: rules_to_list(r) for c, r in R["clusters"].items()}}
    kg = rule_keys(R["global"])
    comp, khas = [], {}
    for c, ru in R["clusters"].items():
        kc = rule_keys(ru)
        comp.append({"Cluster": c, "Jumlah_Rules_Cluster": len(kc), "Rules_Sama_dengan_Global": len(kc & kg),
                     "Rules_Khas_Cluster": len(kc - kg), "Rules_Global_Tidak_Muncul": len(kg - kc)})
        if not ru.empty:
            mask = [(tuple(sorted(a)), tuple(sorted(x))) in (kc - kg) for a, x in zip(ru["antecedents"], ru["consequents"])]
            khas[c] = ru[mask]
        else:
            khas[c] = ru
    R["compare"], R["khas"] = pd.DataFrame(comp), khas
    return R


def rules_view(rules: pd.DataFrame) -> pd.DataFrame:
    if rules is None or rules.empty:
        return pd.DataFrame(columns=["Aturan", "support", "confidence", "lift", "Jumlah_Transaksi"])
    return rules[["Aturan", "support", "confidence", "lift", "leverage", "conviction", "Jumlah_Transaksi"]].copy()


# ----------------------------------------------------------------------------
# 5. Rekomendasi
# ----------------------------------------------------------------------------
def _inv(n):
    out = np.zeros_like(n, dtype=np.float32)
    nz = n > 0
    out[nz] = 1.0 / n[nz]
    return out


def cf_scores(h, M, Mt, n):
    """Skor Item-CF = jumlah cosine similarity produk kandidat terhadap riwayat (h)."""
    inv = _inv(n)
    w = h.astype(np.float32) * inv
    t = M @ w
    s = (Mt @ t) * inv
    s = np.asarray(s).ravel()
    s[h > 0] = 0
    return s


def history_vector(D, products):
    h = np.zeros(len(D["items"]), dtype=np.float32)
    for p in products:
        j = D["item_idx"].get(p)
        if j is not None:
            h[j] = 1
    return h


def apriori_candidates(rule_list, hist):
    out = {}
    for ant, cons, conf, lift, sup, txt in rule_list:
        if ant <= hist:
            for p in cons - hist:
                if p not in out or conf > out[p][0]:
                    out[p] = (conf, lift, txt)
    return out


def _norm(d):
    if not d:
        return {}
    mx = max(d.values())
    return {k: v / mx for k, v in d.items()} if mx > 0 else {}


def recommend(D, R, hist, h, cluster, alpha=0.5, top_n=10, cluster_based=False, metode="hybrid"):
    use_c = cluster_based and cluster is not None and cluster in D["Mc"]
    if use_c:
        s = cf_scores(h, D["Mc"][cluster], D["Mct"][cluster], D["nc"][cluster])
        rl = R["lists"].get(cluster, [])
    else:
        s = cf_scores(h, D["M"], D["Mt"], D["n_all"])
        rl = R["lists"]["global"]
    items = D["items"]
    cf = {items[j]: float(s[j]) for j in np.nonzero(s > 0)[0]}
    info = apriori_candidates(rl, hist)
    if use_c and not info:
        info = apriori_candidates(R["lists"]["global"], hist)
    cf_n = _norm(cf)
    ap_n = _norm({p: v[0] for p, v in info.items()})
    if metode == "cf":
        score = dict(cf_n)
    elif metode == "apriori":
        score = dict(ap_n)
    else:
        score = {p: alpha * cf_n.get(p, 0) + (1 - alpha) * ap_n.get(p, 0) for p in set(cf_n) | set(ap_n)}
    top = sorted(score.items(), key=lambda x: (-x[1], x[0]))[:top_n]
    rows = []
    for p, sc in top:
        conf, lift, txt = info.get(p, (np.nan, np.nan, ""))
        src = "CF + Apriori" if (p in cf_n and p in ap_n) else ("Item-CF" if p in cf_n else "Apriori")
        rows.append({"Produk": p, "Skor": sc, "Skor_CF": cf_n.get(p, 0.0), "Skor_Apriori": ap_n.get(p, 0.0),
                     "Confidence": conf, "Lift": lift, "Aturan": txt, "Sumber": src})
    cols = ["Produk", "Skor", "Skor_CF", "Skor_Apriori", "Confidence", "Lift", "Aturan", "Sumber"]
    return pd.DataFrame(rows, columns=cols)


def recommend_customer(D, R, cid, **kw):
    cid = int(cid)
    hist = D["history"][cid]
    h = history_vector(D, hist)
    return recommend(D, R, hist, h, D["cust_cluster"].get(cid), **kw)


def similar_items(D, item, cluster=None, top_n=10):
    j = D["item_idx"].get(item)
    if j is None:
        return pd.DataFrame(columns=["Produk", "Similarity"])
    if cluster is not None and cluster in D["Mc"]:
        M, Mt, n = D["Mc"][cluster], D["Mct"][cluster], D["nc"][cluster]
    else:
        M, Mt, n = D["M"], D["Mt"], D["n_all"]
    inv = _inv(n)
    u = M[:, j].toarray().ravel()
    s = (Mt @ u) * inv * inv[j]
    s[j] = 0
    idx = np.argsort(-s)[:top_n]
    return pd.DataFrame({"Produk": [D["items"][i] for i in idx], "Similarity": [float(s[i]) for i in idx]}).query("Similarity > 0")


def metrics_one(rec_products, actual, k=K_ATAS):
    rec = list(rec_products)[:k]
    actual = set(actual)
    rel = [1 if p in actual else 0 for p in rec]
    hit = sum(rel)
    prec = hit / k
    rec_ = hit / len(actual) if actual else 0
    f1 = 2 * prec * rec_ / (prec + rec_) if prec + rec_ > 0 else 0
    dcg = sum(v / np.log2(i + 2) for i, v in enumerate(rel))
    idcg = sum(1 / np.log2(i + 2) for i in range(min(len(actual), k)))
    return {"Precision@10": prec, "Recall@10": rec_, "F1@10": f1, "NDCG@10": dcg / idcg if idcg > 0 else 0, "Hit": hit}


# ----------------------------------------------------------------------------
# 6. Agregasi EDA dengan filter (negara & rentang tanggal)
# ----------------------------------------------------------------------------
def eda_aggregates(D, countries=(), d0=None, d1=None):
    df = D["df_clean"]
    d0 = pd.Timestamp(d0) if d0 is not None else df["Date"].min()
    d1 = (pd.Timestamp(d1) if d1 is not None else df["Date"].max()) + pd.Timedelta(days=1)
    dd = df[(df["Date"] >= d0) & (df["Date"] < d1)]
    f = dd[dd["Country"].isin(list(countries))] if countries else dd
    out = {"n_rows": len(f), "n_inv": int(f["BillNo"].nunique())}
    if f.empty:
        return out
    out["revenue"] = float(f["LineTotal"].sum())
    out["basket"] = f.groupby("BillNo").agg(
        Jumlah_Item=("Itemname", "count"), Total_Quantity=("Quantity", "sum"), Total_Transaksi=("LineTotal", "sum"))
    out["monthly"] = f.assign(Bulan=f["Date"].dt.to_period("M").astype(str)).groupby("Bulan").agg(
        Jumlah_Transaksi=("BillNo", "nunique"), Total_Quantity=("Quantity", "sum"),
        Total_Penjualan=("LineTotal", "sum"), Pelanggan=("CustomerID", "nunique")).reset_index()
    out["top_products"] = f.groupby("Itemname").agg(
        Frekuensi=("BillNo", "nunique"), Total_Quantity=("Quantity", "sum"),
        Total_Penjualan=("LineTotal", "sum")).sort_values("Frekuensi", ascending=False).reset_index()
    out["country"] = dd.groupby("Country").agg(
        Invoice=("BillNo", "nunique"), Pelanggan=("CustomerID", "nunique"),
        Penjualan=("LineTotal", "sum")).sort_values("Penjualan", ascending=False).reset_index()
    inv = f.drop_duplicates("BillNo")[["BillNo", "Date"]]
    out["has_hour"] = inv["Date"].dt.hour.nunique() > 1
    out["dow_hour"] = (inv.assign(Hari=inv["Date"].dt.dayofweek, Jam=inv["Date"].dt.hour)
                       .groupby(["Hari", "Jam"]).size().rename("Invoice").reset_index())
    return out
