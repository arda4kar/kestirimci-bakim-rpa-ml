"""RPA Bot-2 (Karar ve uyari botu) - Faz 4 ve Faz 5.

1) ml_predictions'taki yeni tahmini makinenin normal/alarm referans araligiyla karsilastirir.
2) Sinir disi ise bakim ekibine otomatik e-posta uretir. Gercek SMTP yerine .eml dosyasi
   cikti/outbox_eml klasorune yazilir (sifre gerektirmez; Outlook'ta acilabilir).
3) Geri bildirim: hedef saatin gercek degeri geldiginde tahmin/uyari dogrulugu islenir.
"""
from email.message import EmailMessage
from email.utils import format_datetime
import pandas as pd
import config as C
import db

TEAM = "bakim-ekibi@alpha-ambalaj.example"
_last_mail: dict[str, pd.Timestamp] = {}


def classify(mid: str, value: float) -> tuple[str, str]:
    m = C.MACHINES[mid]
    if value > m["alarm_high"]:
        return "ALARM_UST", f"{m['sensor']} ust alarm esigi ({m['alarm_high']} {m['birim']}) asildi"
    if value < m["alarm_low"]:
        return "ALARM_ALT", f"{m['sensor']} alt alarm esigi ({m['alarm_low']} {m['birim']}) altinda"
    lo, hi = m["ideal"]
    if lo <= value <= hi:
        return "NORMAL", ""
    return "IZLEME", "ideal aralik disinda, alarm esigi icinde"


CAUSES = {
    ("M1_Kesme", "ALARM_UST"): "asiri asinma / eksen kacikligi",
    ("M1_Kesme", "ALARM_ALT"): "hareketli parcalarda temassizlik",
    ("M2_Pres", "ALARM_UST"): "hat tikanikligi / kontrol sistemi arizasi",
    ("M2_Pres", "ALARM_ALT"): "yetersiz baski basinci",
    ("M3_Baski", "ALARM_UST"): "sogutma sistemi arizasi / asiri isinma",
    ("M3_Baski", "ALARM_ALT"): "isitma sistemi arizasi / dusuk baski kalitesi",
}


def _write_eml(made_at, target, mid, value, status, reason) -> str:
    m = C.MACHINES[mid]
    msg = EmailMessage()
    msg["From"] = "sirpm-bot2@alpha-ambalaj.example"
    msg["To"] = TEAM
    msg["Subject"] = f"[SIRPM UYARI] {m['ad']} - {m['sensor']} tahmini sinir disi"
    msg["Date"] = format_datetime(pd.Timestamp(made_at).to_pydatetime())
    msg.set_content(
        f"Makine      : {m['ad']} ({mid})\n"
        f"Sensor      : {m['sensor']}\n"
        f"Tahmin      : {value:.2f} {m['birim']}  (hedef saat: {target})\n"
        f"Ideal aralik: {m['ideal'][0]}-{m['ideal'][1]} {m['birim']}\n"
        f"Durum       : {reason}\n"
        f"Olasi neden : {CAUSES.get((mid, status), '-')}\n\n"
        f"Ariza gerceklesmeden onleyici bakim planlayiniz.\n"
        f"Uyari tespit saati: {made_at}\n")
    name = f"{pd.Timestamp(made_at):%Y%m%d_%H%M}_{mid}.eml"
    (C.OUTBOX / name).write_bytes(bytes(msg))
    return name


def reconcile(ts: str) -> None:
    """ts saatinin gercek degeri geldi: bir onceki saatte yapilan tahminlerle kiyasla."""
    pend = db.read_sql(
        "SELECT p.made_at, p.machine_id, p.status, s.value FROM ml_predictions p "
        "JOIN sensor_logs s ON s.ts=p.target_ts AND s.machine_id=p.machine_id "
        "WHERE p.target_ts=:t AND p.actual_value IS NULL", t=ts)
    for r in pend.itertuples():
        if pd.isna(r.value):
            continue
        act_status, _ = classify(r.machine_id, r.value)
        pred_alarm = r.status.startswith("ALARM")
        act_alarm = act_status.startswith("ALARM")
        fb = {(True, True): "DOGRU_ALARM", (True, False): "YANLIS_ALARM",
              (False, True): "KACIRILAN", (False, False): "DOGRU_NORMAL"}[(pred_alarm, act_alarm)]
        db.execute("UPDATE ml_predictions SET actual_value=:a, feedback=:f "
                   "WHERE made_at=:m AND machine_id=:i",
                   a=float(r.value), f=fb, m=r.made_at, i=r.machine_id)


def run(ts: str) -> int:
    """ts saatinde uretilen tahminleri kontrol eder; gereken e-postalari gonderir."""
    reconcile(ts)
    preds = db.read_sql("SELECT * FROM ml_predictions WHERE made_at=:t", t=ts)
    sent = 0
    for r in preds.itertuples():
        status, reason = classify(r.machine_id, r.predicted_value)
        send = 0
        if status.startswith("ALARM"):
            last = _last_mail.get(r.machine_id)
            now = pd.Timestamp(ts)
            if last is None or (now - last) > pd.Timedelta(hours=C.ALERT_COOLDOWN_H):
                f = _write_eml(ts, r.target_ts, r.machine_id, r.predicted_value, status, reason)
                db.execute("INSERT INTO alerts VALUES (:a,:b,:c,:d,:e,:f)",
                           a=ts, b=r.target_ts, c=r.machine_id, d=float(r.predicted_value),
                           e=reason, f=f)
                _last_mail[r.machine_id] = now
                send = 1
                sent += 1
        db.execute("UPDATE ml_predictions SET status=:s, alert_sent=:a "
                   "WHERE made_at=:m AND machine_id=:i",
                   s=status, a=send, m=ts, i=r.machine_id)
    return sent
