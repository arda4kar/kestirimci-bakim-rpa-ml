"""Faz 2: veri on isleme (dogrusal enterpolasyon, std-tabanli aykiri deger, ozellikler).

Aykiri deger (Hampel tipi): bir olcum hem onceki hem sonraki 2 olcumun medyanindan ayni yonde
> K x sigma_fark saparsa izole sivri hata sayilir, NaN yapilip dogrusal enterpolasyonla doldurulur.
sigma_fark = saatlik farklarin saglam (MAD tabanli) std'si. Son olcumde sonraki komsu olmadigindan
yalnizca onceki komsuya gore karar verilir.
"""
import numpy as np
import pandas as pd

K_OUTLIER = 7.0
WINDOW = 24
FEATURES = ["lag1", "lag2", "lag3", "mean6", "mean24", "std24", "diff6"]


def robust_sigma_diff(raw: pd.Series) -> float:
    d = raw.diff().dropna()
    mad = np.median(np.abs(d - np.median(d)))
    return float(1.4826 * mad)


def clean_series(raw: pd.Series, sigma_diff: float) -> tuple[pd.Series, dict]:
    """Ham seriyi temizler. Doner: temiz seri, {'nan': eksik sayisi, 'outlier': aykiri sayisi}."""
    x = raw.astype(float).copy()
    n_nan = int(x.isna().sum())
    vals = x.to_numpy().copy()
    ok = np.where(~np.isnan(vals))[0]          # gecerli olcumlerin konumlari
    v = vals[ok]
    thr = K_OUTLIER * sigma_diff
    n_out = 0
    flag = np.zeros(len(v), dtype=bool)
    for j in range(2, len(v)):
        prev = np.median(v[j - 2:j])
        d_prev = v[j] - prev
        if abs(d_prev) <= thr:
            continue
        if j + 1 < len(v):
            nxt = np.median(v[j + 1:j + 3])
            d_next = v[j] - nxt
            # izole sivri hata: iki komsuluktan da ayni yonde buyuk sapma.
            # Seviye degisimi (bakim sonrasi atlama) bir tarafa yakin olacagindan elenmez.
            if abs(d_next) > thr and np.sign(d_prev) == np.sign(d_next):
                flag[j] = True
        else:
            flag[j] = True                      # son olcum: ileri komsu yok, nedensel kural
    vals[ok[flag]] = np.nan
    n_out = int(flag.sum())
    s = pd.Series(vals, index=x.index)
    s = s.interpolate(method="linear", limit_direction="both")
    return s, {"nan": n_nan, "outlier": n_out}


def make_features(clean: pd.Series) -> pd.DataFrame:
    f = pd.DataFrame(index=clean.index)
    f["lag1"] = clean
    f["lag2"] = clean.shift(1)
    f["lag3"] = clean.shift(2)
    f["mean6"] = clean.rolling(6).mean()
    f["mean24"] = clean.rolling(WINDOW).mean()
    f["std24"] = clean.rolling(WINDOW).std()
    f["diff6"] = clean - clean.shift(6)
    return f[FEATURES]
