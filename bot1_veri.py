"""RPA Bot-1 (Veri toplama botu) - UiPath akisinin Python karsiligi.

Makaledeki gorev: kontrol sistemlerinden/sensorlerden saatlik veriyi cek -> SQL'e yaz.
Burada kaynak, simulatorun urettigi IoT akis dosyasidir (iot_stream.csv).
"""
import pandas as pd
import config as C
import db

_stream = None


def _load():
    global _stream
    if _stream is None:
        _stream = pd.read_csv(C.STREAM_CSV)
    return _stream


def run(ts_from: str, ts_to: str) -> int:
    """[ts_from, ts_to] araligindaki olcumleri sensor_logs tablosuna aktarir."""
    s = _load()
    chunk = s[(s["ts"] >= ts_from) & (s["ts"] <= ts_to)][["ts", "machine_id", "value"]]
    chunk.to_sql("sensor_logs", db.engine(), if_exists="append", index=False)
    return len(chunk)
