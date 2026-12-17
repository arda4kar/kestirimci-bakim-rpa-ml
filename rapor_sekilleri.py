"""Rapor icin ek sekiller (mimari diyagramlar) ve istatistik dokumu."""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import pandas as pd
import config as C
import db

plt.rcParams.update({"font.size": 9, "figure.dpi": 150})


def box(ax, x, y, w, h, text, fc="#e8f0f8", ec="#2a7ab0", fs=8.5, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                fc=fc, ec=ec, lw=1.2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
            fontweight="bold" if bold else "normal", wrap=True)


def arrow(ax, p, q, text=None, rad=0.0):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=12, lw=1.1,
                                 color="0.25", connectionstyle=f"arc3,rad={rad}"))
    if text:
        ax.text((p[0] + q[0]) / 2, (p[1] + q[1]) / 2 + 0.12, text, ha="center", fontsize=7.5, color="0.3")


def phases():
    fig, ax = plt.subplots(figsize=(9, 3.1))
    ax.set_xlim(0, 12); ax.set_ylim(-0.3, 4); ax.axis("off")
    labels = ["Faz 1\nAltyapı\ndeğerlendirmesi\n(K1-2)", "Faz 2\nVeri toplama ve\nön işleme\notomasyonu (K3-5)",
              "Faz 3\nMakine öğrenimi\nuygulaması\n(K6-8)", "Faz 4\nSonuçların RPA\nile entegrasyonu\n(K9-11)",
              "Faz 5\nAksiyon ve\ngeri bildirim\n(K12-15)", "Faz 6\nSürekli öğrenme ve\nsürdürülebilirlik\n(K16-18)"]
    for i, t in enumerate(labels):
        x = 0.1 + i * 1.97
        box(ax, x, 1.6, 1.7, 1.7, t, fs=7.6)
        if i < 5:
            arrow(ax, (x + 1.72, 2.45), (x + 1.95, 2.45))
    arrow(ax, (11.0, 1.55), (1.0, 1.55), rad=-0.22)
    ax.text(6, 0.75, "Geri besleme: model ve botların periyodik gözden geçirilmesi", ha="center",
            fontsize=8, color="0.3")
    fig.tight_layout(); fig.savefig(C.OUT / "sekil_faz_diyagrami.png"); plt.close(fig)


def architecture(prefix: str, title_l1, title_l2, title_l3, items):
    pass


def arch_makale():
    fig, ax = plt.subplots(figsize=(9, 4.4))
    ax.set_xlim(0, 12); ax.set_ylim(0, 6); ax.axis("off")
    ax.text(0.1, 5.65, "Katman 1: Saha ve IoT", fontsize=9, fontweight="bold")
    ax.text(0.1, 3.85, "Katman 2: Veri ve ML motoru (hibrit bulut sanal makine)", fontsize=9, fontweight="bold", zorder=5, bbox=dict(fc="white", ec="none", pad=1.5))
    ax.text(0.1, 1.95, "Katman 3: Karar ve otomatik uyarı", fontsize=9, fontweight="bold")
    box(ax, 0.2, 4.55, 3.3, 0.85, "Sensörler: titreşim, basınç, sıcaklık")
    box(ax, 4.5, 4.55, 2.6, 0.85, "IoT ağ geçitleri\n(LTE / Wi-Fi)")
    box(ax, 8.1, 4.55, 3.5, 0.85, "Merkezi operasyon sistemi")
    arrow(ax, (3.5, 4.97), (4.5, 4.97)); arrow(ax, (7.1, 4.97), (8.1, 4.97))
    box(ax, 0.2, 2.7, 3.3, 0.9, "UiPath RPA Bot-1\n(saatlik, son 24 saat)", fc="#fdf1dc", ec="#c98a1b")
    box(ax, 4.5, 2.7, 2.6, 0.9, "SQL veritabanı", fc="#eaf5ea", ec="#3a8a3a")
    box(ax, 8.1, 2.7, 3.5, 0.9, "Python ML servisi\n(Pandas, Scikit-learn CART)")
    arrow(ax, (9.85, 4.55), (2.0, 3.6), rad=0.0)
    arrow(ax, (3.5, 3.15), (4.5, 3.15)); arrow(ax, (8.1, 3.15), (7.1, 3.15))
    box(ax, 0.2, 0.5, 3.7, 0.95, "UiPath RPA Bot-2\n(tahmini referans aralıkla kıyaslar)", fc="#fdf1dc", ec="#c98a1b")
    box(ax, 4.7, 0.5, 2.5, 0.95, "Normal: kayıt altına\nal ve izle", fc="#f4f4f4", ec="0.5")
    box(ax, 8.0, 0.5, 3.6, 0.95, "Sınır dışı: Outlook ile bakım\nekibine otomatik e-posta", fc="#fbe6e6", ec="#c0392b")
    arrow(ax, (5.9, 2.7), (2.0, 1.45)); arrow(ax, (3.9, 0.97), (4.7, 0.97)); arrow(ax, (3.9, 1.2), (8.0, 1.2), rad=-0.2)
    fig.tight_layout(); fig.savefig(C.OUT / "sekil_mimari_makale.png"); plt.close(fig)


def arch_prototip():
    fig, ax = plt.subplots(figsize=(9, 4.0))
    ax.set_xlim(0, 12); ax.set_ylim(0, 5); ax.axis("off")
    box(ax, 0.1, 3.4, 2.4, 1.1, "simulator.py\nsentetik IoT akışı\n(iot_stream.csv)", fc="#f4f4f4", ec="0.5")
    box(ax, 3.2, 3.4, 2.4, 1.1, "bot1_veri.py\nBot-1: veriyi SQL'e\naktarır", fc="#fdf1dc", ec="#c98a1b")
    box(ax, 6.3, 3.4, 2.4, 1.1, "SQLite (sirpm.db)\nsensor_logs\nml_predictions, alerts", fc="#eaf5ea", ec="#3a8a3a")
    box(ax, 9.4, 3.4, 2.4, 1.1, "preprocessing.py\nenterpolasyon,\naykırı değer, özellik")
    box(ax, 9.4, 1.5, 2.4, 1.1, "train_cart.py /\npredict_engine.py\nCART, saatlik tahmin")
    box(ax, 6.3, 1.5, 2.4, 1.1, "bot2_uyari.py\nBot-2: eşik kontrolü,\ngeri bildirim", fc="#fdf1dc", ec="#c98a1b")
    box(ax, 3.2, 1.5, 2.4, 1.1, "outbox_eml/\nbakım ekibine .eml\nuyarıları", fc="#fbe6e6", ec="#c0392b")
    box(ax, 0.1, 1.5, 2.4, 1.1, "kpi.py\nMTBF, MTTR, maliyet,\ngrafikler", fc="#f4f4f4", ec="0.5")
    arrow(ax, (2.5, 3.95), (3.2, 3.95)); arrow(ax, (5.6, 3.95), (6.3, 3.95))
    arrow(ax, (8.7, 3.95), (9.4, 3.95)); arrow(ax, (10.6, 3.4), (10.6, 2.6))
    arrow(ax, (9.4, 2.05), (8.7, 2.05)); arrow(ax, (6.3, 2.05), (5.6, 2.05))
    arrow(ax, (7.5, 3.4), (7.5, 2.6))
    arrow(ax, (3.2, 2.05), (2.5, 2.05))
    ax.text(6, 0.6, "run_live.py: 7-12. aylarda her çalışma saatinde Bot-1, tahmin motoru ve Bot-2'yi sırayla çalıştırır;\n"
                    "her canlı ay başında modeli yeniden eğitir (sürekli öğrenme).",
            ha="center", fontsize=8, color="0.3")
    fig.tight_layout(); fig.savefig(C.OUT / "sekil_mimari_prototip.png"); plt.close(fig)


def stats():
    fb = db.read_sql("SELECT machine_id, feedback, COUNT(*) n FROM ml_predictions "
                     "WHERE feedback IS NOT NULL GROUP BY 1,2")
    em = db.read_sql("SELECT machine_id, COUNT(*) n FROM alerts GROUP BY 1")
    out = {"geri_bildirim": fb.to_dict("records"), "email_makine": em.to_dict("records")}
    tot = fb.groupby("feedback")["n"].sum().to_dict()
    out["geri_bildirim_toplam"] = tot
    (C.OUT / "rapor_istatistik.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    phases(); arch_makale(); arch_prototip(); stats()

