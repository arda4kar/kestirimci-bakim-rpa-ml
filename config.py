"""SIRPM prototipi ortak ayarlar (Patricio vd., 2025 - Alpha Sirketi vakasi)."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
OUT = ROOT / "cikti"
MODELS = ROOT / "modeller"
OUTBOX = OUT / "outbox_eml"
for p in (DATA, OUT, MODELS, OUTBOX):
    p.mkdir(parents=True, exist_ok=True)

DB_URL = f"sqlite:///{(DATA / 'sirpm.db').as_posix()}"
STREAM_CSV = DATA / "iot_stream.csv"        # IoT akisinin simulasyonu (Bot-1 buradan okur)
EPISODES_CSV = DATA / "episodes_gercek.csv"  # sadece degerlendirme icin gizli gercek ariza kaydi

SEED = 42

# Makaledeki takvim: gunde 2 vardiya x 8 sa = 16 sa, ayda 22 gun = 352 sa
HOURS_PER_DAY = 16
DAYS_PER_MONTH = 22
HOURS_PER_MONTH = HOURS_PER_DAY * DAYS_PER_MONTH  # 352
N_MONTHS = 12
TRAIN_MONTHS = range(1, 6)   # 1-5. ay: tarihsel veri ve egitim
LIVE_MONTHS = range(7, 13)   # 7-12. ay: canli (6. ay devreye alma/dogrulama)
START_DATE = "2025-01-06"    # Pazartesi

# Makine -> sensor, ideal aralik ve alarm esikleri (makale Faz 4)
MACHINES = {
    "M1_Kesme": dict(ad="Kagit Kesme Makinesi", sensor="Titresim", birim="mm/s",
                     ideal=(1.0, 1.3), alarm_low=1.0, alarm_high=1.5,
                     noise_sd=0.05, table13=[1.2, 1.3, 1.4, 1.5, 1.3]),
    "M2_Pres": dict(ad="Hidrolik Pres", sensor="Basinc", birim="bar",
                    ideal=(145.0, 150.0), alarm_low=140.0, alarm_high=155.0,
                    noise_sd=1.0, table13=[150, 145, 140, 138, 142]),
    "M3_Baski": dict(ad="Flekso Baski Makinesi", sensor="Sicaklik", birim="C",
                     ideal=(75.0, 80.0), alarm_low=70.0, alarm_high=85.0,
                     noise_sd=0.9, table13=[75, 78, 80, 82, 77]),
}

EPISODES_PER_MACHINE_MONTH = 5      # 3 makine x 5 = 15 ariza/ay (makale: uygulama oncesi)
DEGRADATION_HOURS = (10, 18)        # ariza oncesi bozulma suresi (calisma saati)
GLITCH_RATE = 0.006                 # sensor sivri hatasi orani
NAN_RATE = 0.012                    # eksik olcum orani

# Makaledeki sabit KPI girdileri (birim maliyetler)
REACTIVE_REPAIR_H = 12.0            # plansiz arizada tamir suresi (makale: MTTR once)
PREVENTIVE_REPAIR_H = 4.0           # uyariyla yapilan onleyici mudahale (makale: MTTR sonra)
REACTIVE_COST_EUR = 2500.0
PREVENTIVE_COST_EUR = 1200.0
DOWNTIME_COST_EUR_PER_H = 3500.0 / 180.0   # makale: 3500 EUR/ay plansiz durus / 180 sa

ALERT_COOLDOWN_H = 6                # ayni makine icin tekrar e-posta bekleme suresi


def op_hours() -> pd.DatetimeIndex:
    """Tum calisma saatleri (hafta ici, 06:00-21:00 arasi 16 saat)."""
    days = pd.bdate_range(START_DATE, periods=DAYS_PER_MONTH * N_MONTHS)
    idx = [d + pd.Timedelta(hours=6 + h) for d in days for h in range(HOURS_PER_DAY)]
    return pd.DatetimeIndex(idx)


def month_of(i: int) -> int:
    return i // HOURS_PER_MONTH + 1
