"""Faz 3-4: saatlik tahmin motoru (makaledeki 'Integrated Computing Service').

Her saat: SQL'den son 24 saatlik veriyi okur -> temizler -> CART ile bir sonraki calisma
saatinin degerini tahmin eder -> ml_predictions tablosuna yazar.
"""
import joblib
import pandas as pd
import config as C
import db
import preprocessing as P

_HOURS = [t.strftime("%Y-%m-%d %H:%M") for t in C.op_hours()]
_NEXT = {a: b for a, b in zip(_HOURS[:-1], _HOURS[1:])}
_models = {}


def reload_models():
    for mid in C.MACHINES:
        _models[mid] = joblib.load(C.MODELS / f"cart_{mid}.joblib")


def predict(ts: str) -> int:
    if not _models:
        reload_models()
    target = _NEXT.get(ts)
    if target is None:
        return 0
    rows = []
    for mid in C.MACHINES:
        w = db.read_sql(
            "SELECT ts, value FROM sensor_logs WHERE machine_id=:m AND ts<=:t "
            "ORDER BY ts DESC LIMIT :n", m=mid, t=ts, n=P.WINDOW).iloc[::-1]
        if len(w) < P.WINDOW:
            continue
        clean, _ = P.clean_series(w.set_index("ts")["value"], _models[mid]["sigma_diff"])
        x = P.make_features(clean).iloc[[-1]]
        yhat = float(x["lag1"].iloc[0] + _models[mid]["model"].predict(x)[0])
        rows.append(dict(made_at=ts, target_ts=target, machine_id=mid, predicted_value=yhat))
    if rows:
        pd.DataFrame(rows).to_sql("ml_predictions", db.engine(), if_exists="append", index=False)
    return len(rows)
