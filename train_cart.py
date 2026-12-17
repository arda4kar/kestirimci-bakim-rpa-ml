"""Faz 3: Makine ogrenimi - CART regresyon agaci (makine basina bir model).

Hedef: bir sonraki calisma saatindeki degisim (dy); tahmin = son deger + dy. Boylece agac yaprak
ortalamalariyla seviyeyi yumusatmaz, egilimi ogrenir (ilk denemede dogrudan seviye tahmini
alarm bolgesindeki tepeleri yakalayamadi: titresimde 30 arizanin yalniz 3'u). %80 egitim / %20 dogrulama (kronolojik).
Hiperparametre: GridSearchCV + TimeSeriesSplit (egitim kisminda). Normalizasyon: StandardScaler.
"""
import json
import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GridSearchCV, TimeSeriesSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeRegressor

import config as C
import db
import preprocessing as P

GRID = {"tree__max_depth": [3, 4, 5, 6, 8, 10], "tree__min_samples_leaf": [3, 5, 10, 20]}


def train(upto_ts: str, tag: str = "ilk", verbose: bool = True) -> dict:
    results = {}
    for mid in C.MACHINES:
        df = db.read_sql(
            "SELECT ts, value FROM sensor_logs WHERE machine_id=:m AND ts<=:t ORDER BY ts",
            m=mid, t=upto_ts)
        raw = df.set_index("ts")["value"]
        sig = P.robust_sigma_diff(raw)
        clean, info = P.clean_series(raw, sig)
        X = P.make_features(clean)
        y = clean.shift(-1)
        d = pd.concat([X, y.rename("y")], axis=1).dropna()
        d["dy"] = d["y"] - d["lag1"]   # hedef: bir sonraki saatteki degisim (tahmin = lag1 + dy)
        n_tr = int(len(d) * 0.8)
        tr, va = d.iloc[:n_tr], d.iloc[n_tr:]

        pipe = Pipeline([("scaler", StandardScaler()),
                         ("tree", DecisionTreeRegressor(random_state=C.SEED))])
        gs = GridSearchCV(pipe, GRID, cv=TimeSeriesSplit(4),
                          scoring="neg_mean_squared_error", n_jobs=1)
        gs.fit(tr[P.FEATURES], tr["dy"])
        model = gs.best_estimator_
        pred = va["lag1"].to_numpy() + model.predict(va[P.FEATURES])
        res = dict(
            n_train=len(tr), n_val=len(va), sigma_diff=sig,
            best_params={k.replace("tree__", ""): int(v) for k, v in gs.best_params_.items()},
            R2=float(r2_score(va["y"], pred)),
            MAE=float(mean_absolute_error(va["y"], pred)),
            RMSE=float(np.sqrt(mean_squared_error(va["y"], pred))),
            naive_MAE=float(mean_absolute_error(va["y"], va["lag1"])),
            cleaning=info,
        )
        joblib.dump({"model": model, "sigma_diff": sig}, C.MODELS / f"cart_{mid}.joblib")
        results[mid] = res
        if verbose:
            print(f"[train:{tag}] {mid}: R2={res['R2']:.3f} MAE={res['MAE']:.3f} "
                  f"RMSE={res['RMSE']:.3f} (naif MAE={res['naive_MAE']:.3f}) {res['best_params']}")
    (C.OUT / f"egitim_metrikleri_{tag}.json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    return results
