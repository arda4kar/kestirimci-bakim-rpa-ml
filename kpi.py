"""Faz 6: KPI hesabi (MTBF, MTTR, maliyet, uyari basarimi) ve grafikler.

Yontem: simulatorun gercek ariza bolumleri (episodes_gercek.csv) ile canli donemde (7-12. ay)
gonderilen e-postalar karsilastirilir. Ariza bolumu bitmeden (en az 1 saat once) e-posta gelmisse
'onlenmis' sayilir (4 sa planli mudahale); gelmemisse plansiz ariza (12 sa tamir).
Uygulama oncesi senaryo: tum bolumler plansiz ariza (12 sa, 2.500 EUR).
"""
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import config as C
import db
import preprocessing as P
import bot2_uyari

HOURS = [t.strftime("%Y-%m-%d %H:%M") for t in C.op_hours()]
IDX = {t: i for i, t in enumerate(HOURS)}
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "figure.dpi": 130})
COL = {"M1_Kesme": "#1f77b4", "M2_Pres": "#2ca02c", "M3_Baski": "#d62728"}


def comma(ax, x: bool = True):
    """Eksen sayilarinda ondalik virgul (DEU yazim kilavuzu). Kategorik x ekseninde x=False."""
    from matplotlib.ticker import FuncFormatter
    f = FuncFormatter(lambda v, _: f"{v:g}".replace(".", ","))
    if x:
        ax.xaxis.set_major_formatter(f)
    ax.yaxis.set_major_formatter(f)


def compute() -> dict:
    ep = pd.read_csv(C.EPISODES_CSV)
    ep = ep[ep["month"].isin(C.LIVE_MONTHS)].copy()
    ep["i0"] = ep["start_ts"].map(IDX)
    ep["i1"] = ep["fail_ts"].map(IDX)
    al = db.read_sql("SELECT * FROM alerts")
    al["i"] = al["made_at"].map(IDX)

    leads, prevented, tp_mail = [], [], 0
    for r in ep.itertuples():
        a = al[(al.machine_id == r.machine_id) & (al.i >= r.i0) & (al.i <= r.i1 - 1)]
        if len(a):
            prevented.append(True)
            leads.append(int(r.i1 - a.i.min()))
        else:
            prevented.append(False)
    ep["prevented"] = prevented

    def in_window(row):
        w = ep[(ep.machine_id == row.machine_id) & (ep.i0 - 1 <= row.i) & (row.i <= ep.i1)]
        return len(w) > 0
    al["tp"] = al.apply(in_window, axis=1) if len(al) else False
    n_mail, n_tp = len(al), int(al["tp"].sum()) if len(al) else 0

    # gozlenen degerin esik asimina gore (ML'siz, reaktif) erken tespit suresi
    obs_leads = []
    for r in ep.itertuples():
        raw = db.read_sql("SELECT ts,value FROM sensor_logs WHERE machine_id=:m ORDER BY ts",
                          m=r.machine_id).set_index("ts")["value"]
        clean, _ = P.clean_series(raw, P.robust_sigma_diff(raw))
        seg = clean.iloc[r.i0:r.i1 + 1]
        hit = [IDX[t] for t, v in seg.items() if bot2_uyari.classify(r.machine_id, v)[0].startswith("ALARM")]
        obs_leads.append(r.i1 - min(hit) if hit else 0)

    months = len(list(C.LIVE_MONTHS))
    F = len(ep) / months                       # ayda ariza bolumu
    Pn = ep["prevented"].sum() / months       # ayda onlenen
    U = F - Pn                                # ayda plansiz ariza
    op = C.HOURS_PER_MONTH
    before = dict(
        ariza_ay=F, MTBF=op / F, MTTR=C.REACTIVE_REPAIR_H,
        plansiz_durus_saat=F * C.REACTIVE_REPAIR_H,
        tamir_maliyeti=F * C.REACTIVE_COST_EUR,
        durus_maliyeti=F * C.REACTIVE_REPAIR_H * C.DOWNTIME_COST_EUR_PER_H,
    )
    after = dict(
        ariza_ay=U, MTBF=op / U if U > 0 else float("inf"),
        MTTR=(Pn * C.PREVENTIVE_REPAIR_H + U * C.REACTIVE_REPAIR_H) / F,
        plansiz_durus_saat=U * C.REACTIVE_REPAIR_H,
        planli_mudahale_saat=Pn * C.PREVENTIVE_REPAIR_H,
        tamir_maliyeti=Pn * C.PREVENTIVE_COST_EUR + U * C.REACTIVE_COST_EUR,
        durus_maliyeti=U * C.REACTIVE_REPAIR_H * C.DOWNTIME_COST_EUR_PER_H,
    )
    for d in (before, after):
        d["toplam_maliyet"] = d["tamir_maliyeti"] + d["durus_maliyeti"]
    recall = Pn / F
    prec = n_tp / n_mail if n_mail else float("nan")
    out = dict(
        canli_ay=months, ariza_bolumu=len(ep), onlenen=int(ep["prevented"].sum()),
        email_sayisi=n_mail, dogru_email=n_tp, yanlis_email=n_mail - n_tp,
        yakalama_orani_recall=recall, kesinlik_precision=prec,
        F1=2 * recall * prec / (recall + prec) if n_mail and recall + prec > 0 else 0.0,
        ort_onceden_uyari_ML_saat=float(np.mean(leads)) if leads else 0.0,
        ort_onceden_uyari_gozlem_saat=float(np.mean(obs_leads)),
        once=before, sonra=after,
    )
    # sensor bazli
    per = {}
    for mid in C.MACHINES:
        e = ep[ep.machine_id == mid]
        per[mid] = dict(ariza=len(e), onlenen=int(e["prevented"].sum()))
    out["makine_bazli"] = per
    (C.OUT / "kpi.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    return out


def figures(k: dict) -> None:
    # 1) Tahmin vs gercek, 8. ay (352 saat) - makale Sekil 4-6 benzeri
    m8 = (HOURS[7 * C.HOURS_PER_MONTH], HOURS[8 * C.HOURS_PER_MONTH - 1])
    for mid, m in C.MACHINES.items():
        p = db.read_sql("SELECT target_ts, predicted_value FROM ml_predictions "
                        "WHERE machine_id=:m AND target_ts BETWEEN :a AND :b ORDER BY target_ts",
                        m=mid, a=m8[0], b=m8[1])
        raw = db.read_sql("SELECT ts,value FROM sensor_logs WHERE machine_id=:m ORDER BY ts", m=mid)
        s = raw.set_index("ts")["value"]
        clean, _ = P.clean_series(s, P.robust_sigma_diff(s))
        act = clean.loc[p["target_ts"]]
        x = np.arange(len(p))
        fig, ax = plt.subplots(figsize=(9, 3.6))
        ax.plot(x, act.values, color="0.55", lw=1, label="Gerçek (temizlenmiş)")
        ax.plot(x, p["predicted_value"].values, color=COL[mid], lw=1.2, label="CART tahmini")
        ax.axhline(m["alarm_high"], color="k", ls="--", lw=1)
        ax.axhline(m["alarm_low"], color="k", ls="--", lw=1, label="Alarm eşikleri")
        ax.axhspan(*m["ideal"], color="0.9", zorder=0, label="İdeal aralık")
        ax.set_xlabel("Çalışma saati (8. ay, 352 saat)")
        ax.set_ylabel(f"{m['sensor']} ({m['birim']})")
        ax.set_title(f"{m['ad']}: bir sonraki saat tahmini")
        comma(ax)
        ax.legend(ncol=4, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.22), frameon=False)
        fig.tight_layout()
        fig.savefig(C.OUT / f"sekil_tahmin_{mid}.png")
        plt.close(fig)

    # 2) Once/sonra KPI
    b, a = k["once"], k["sonra"]
    items = [("MTBF (saat)", b["MTBF"], a["MTBF"]), ("MTTR (saat)", b["MTTR"], a["MTTR"]),
             ("Plansız duruş (saat/ay)", b["plansiz_durus_saat"], a["plansiz_durus_saat"]),
             ("Toplam maliyet (€/ay)", b["toplam_maliyet"], a["toplam_maliyet"])]
    fig, axs = plt.subplots(1, 4, figsize=(11, 3.2))
    for ax, (t, v0, v1) in zip(axs, items):
        ax.bar(["Önce", "Sonra"], [v0, v1], color=["#999999", "#2a7ab0"])
        for i, v in enumerate([v0, v1]):
            ax.text(i, v, f"{v:,.1f}".replace(",", " ").replace(".", ","), ha="center", va="bottom", fontsize=9)
        ax.set_title(t, fontsize=10)
        ax.set_ylim(0, max(v0, v1) * 1.2)
        comma(ax, x=False)
    fig.tight_layout()
    fig.savefig(C.OUT / "sekil_kpi_once_sonra.png")
    plt.close(fig)

    # 3) Temizleme ornegi
    mid = "M2_Pres"
    raw = db.read_sql("SELECT ts,value FROM sensor_logs WHERE machine_id=:m ORDER BY ts", m=mid)
    s = raw.set_index("ts")["value"]
    clean, _ = P.clean_series(s, P.robust_sigma_diff(s))
    lo, hi = 6 * C.HOURS_PER_MONTH, 6 * C.HOURS_PER_MONTH + 200
    fig, ax = plt.subplots(figsize=(9, 3.4))
    ax.plot(range(hi - lo), s.iloc[lo:hi].values, "o", ms=3, color="#d62728", label="Ham (NaN ve sivri hata dahil)")
    ax.plot(range(hi - lo), clean.iloc[lo:hi].values, color="#2a7ab0", lw=1.2, label="Temizlenmiş")
    ax.set_xlabel("Çalışma saati"); ax.set_ylabel("Basınç (bar)")
    ax.legend(frameon=False, fontsize=8, ncol=2)
    comma(ax)
    fig.tight_layout(); fig.savefig(C.OUT / "sekil_temizleme.png"); plt.close(fig)


if __name__ == "__main__":
    k = compute()
    figures(k)
    print(json.dumps(k, indent=2, ensure_ascii=False))
