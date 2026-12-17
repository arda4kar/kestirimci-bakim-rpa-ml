"""SQL katmani (SQLAlchemy + SQLite). Makaledeki SQL veritabaninin yerine gecer."""
import pandas as pd
from sqlalchemy import create_engine, text
import config as C

_engine = None


def engine():
    global _engine
    if _engine is None:
        _engine = create_engine(C.DB_URL)
    return _engine


SCHEMA = [
    """CREATE TABLE IF NOT EXISTS sensor_logs (
        ts TEXT NOT NULL, machine_id TEXT NOT NULL, value REAL,
        PRIMARY KEY (ts, machine_id))""",
    """CREATE TABLE IF NOT EXISTS ml_predictions (
        made_at TEXT NOT NULL, target_ts TEXT NOT NULL, machine_id TEXT NOT NULL,
        predicted_value REAL, status TEXT, alert_sent INTEGER DEFAULT 0,
        actual_value REAL, feedback TEXT,
        PRIMARY KEY (made_at, machine_id))""",
    """CREATE TABLE IF NOT EXISTS alerts (
        made_at TEXT, target_ts TEXT, machine_id TEXT, predicted_value REAL,
        reason TEXT, eml_file TEXT)""",
]


def reset():
    with engine().begin() as c:
        for t in ("sensor_logs", "ml_predictions", "alerts"):
            c.execute(text(f"DROP TABLE IF EXISTS {t}"))
        for s in SCHEMA:
            c.execute(text(s))


def read_sql(sql: str, **params) -> pd.DataFrame:
    return pd.read_sql(text(sql), engine(), params=params)


def execute(sql: str, **params):
    with engine().begin() as c:
        c.execute(text(sql), params)
