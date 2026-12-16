"""notebook_results.py - angka hasil run notebook FP_DMV_Kel13 (evaluasi memakai data validation & testing).

Evaluasi penuh (tuning alpha + 6 model + Wilcoxon) berjalan lama, jadi di dashboard
nilainya diambil langsung dari output notebook agar identik dengan laporan.
"""
import numpy as np
import pandas as pd

ALPHA = [round(a * 0.1, 1) for a in range(11)]

_gen = dict(
    P=[.0614, .0806, .0806, .0808, .0805, .0809, .0813, .0805, .0810, .0803, .0761],
    R=[.0332, .0506, .0507, .0505, .0505, .0506, .0505, .0500, .0503, .0501, .0480],
    F=[.0348, .0492, .0494, .0492, .0491, .0493, .0494, .0488, .0493, .0492, .0469],
    N=[.0769, .0965, .0974, .0979, .0978, .0979, .0977, .0979, .0976, .0963, .0915],
    C=[.0489, .2094, .2094, .2094, .2094, .2094, .2094, .2100, .2117, .2149, .2166])
_clu = dict(
    P=[.0623, .0792, .0788, .0783, .0787, .0791, .0791, .0783, .0783, .0766, .0720],
    R=[.0351, .0511, .0499, .0496, .0499, .0499, .0494, .0500, .0499, .0493, .0455],
    F=[.0357, .0487, .0482, .0480, .0483, .0483, .0482, .0479, .0481, .0472, .0442],
    N=[.0789, .0959, .0957, .0958, .0960, .0967, .0962, .0960, .0949, .0925, .0870],
    C=[.0714, .3160, .3160, .3160, .3160, .3160, .3160, .3180, .3217, .3251, .3300])


def _tuning():
    rows = []
    for nama, d in (("General", _gen), ("Cluster-Based", _clu)):
        for i, a in enumerate(ALPHA):
            rows.append({"Skenario": nama, "Alpha_CF": a, "Alpha_Apriori": round(1 - a, 1),
                         "Precision@10": d["P"][i], "Recall@10": d["R"][i], "F1@10": d["F"][i],
                         "NDCG@10": d["N"][i], "Catalog Coverage": d["C"][i]})
    return pd.DataFrame(rows)


TUNING = _tuning()
BEST_ALPHA = {"General": 0.3, "Cluster-Based": 0.5}

TEST = pd.DataFrame([
    ["General - Apriori", np.nan, .0428, .0289, .0268, .0534, .0443],
    ["General - Item-CF", np.nan, .0566, .0424, .0380, .0680, .2260],
    ["General - Hybrid", 0.3, .0592, .0451, .0397, .0712, .2214],
    ["Cluster-Based - Apriori", np.nan, .0426, .0274, .0261, .0522, .0580],
    ["Cluster-Based - Item-CF", np.nan, .0556, .0404, .0371, .0659, .3371],
    ["Cluster-Based - Hybrid", 0.5, .0571, .0419, .0378, .0698, .3237],
], columns=["Model", "Alpha_CF", "Precision@10", "Recall@10", "F1@10", "NDCG@10", "Catalog Coverage"])
TEST["Skenario"] = TEST["Model"].str.split(" - ").str[0]
TEST["Metode"] = TEST["Model"].str.split(" - ").str[1]

WILCOXON = pd.DataFrame([
    ["NDCG@10", 1274, 0.0, 44191.5, 0.284418, "Tidak ada bukti perbedaan signifikan"],
    ["F1@10", 1274, 0.0, 7156.0, 0.061246, "Tidak ada bukti perbedaan signifikan"],
], columns=["Metrik", "N pasangan", "Median selisih (Cluster − General)", "Statistik W", "p-value", "Keputusan"])

SENSITIVITY = pd.DataFrame([
    ["Global", .005, 2953, 1200], ["Global", .010, 919, 454], ["Global", .015, 457, 172],
    ["Cluster 0", .005, 2434, 1152], ["Cluster 0", .010, 657, 169], ["Cluster 0", .015, 298, 32],
    ["Cluster 1", .005, 3377, 1321], ["Cluster 1", .010, 1103, 572], ["Cluster 1", .015, 530, 258],
    ["Cluster 2", .005, 2695, 1255], ["Cluster 2", .010, 775, 315], ["Cluster 2", .015, 366, 87],
], columns=["Model", "Minimum Support", "Frequent Itemsets", "Rules (lift>1)"])

K_TABLE = pd.DataFrame({
    "K": list(range(2, 11)),
    "Inertia": [6783.16, 4247.13, 3201.79, 2726.75, 2364.91, 2138.75, 1938.08, 1797.39, 1671.59],
    "Silhouette Score": [.4073, .4155, .3807, .3449, .3325, .3016, .3000, .2826, .2820]})

RULE_SUMMARY_NOTEBOOK = pd.DataFrame([
    ["Global - seluruh transaksi", 12195, 1958, 1691, .0144, .5351, 15.66, 68.06],
    ["Global - CustomerID tersedia", 11143, 1028, 887, .0138, .5704, 23.38, 72.74],
    ["Cluster 0", 1363, 668, 225, .0137, .6073, 29.79, 90.87],
    ["Cluster 1", 8010, 1291, 1276, .0144, .5497, 18.84, 69.99],
    ["Cluster 2", 1770, 817, 524, .0132, .6314, 32.04, 76.43],
], columns=["Model", "Transaksi", "Frequent Itemsets", "Rules (lift>1)", "Rata² Support", "Rata² Confidence", "Rata² Lift", "Lift Tertinggi"])
