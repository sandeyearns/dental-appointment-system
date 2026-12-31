"""One-time load: CSV -> MySQL. Run: python -m database.load_csv"""

from datetime import datetime
from pathlib import Path
import pandas as pd
from sqlalchemy import text
from dental_agent.db import engine

ROOT = Path(__file__).resolve().parent.parent


def read_csv(shift_to_future=True):
    df = pd.read_csv(ROOT / "doctor_availability.csv", dtype={"patient_to_attend": str})
    df["date_slot"] = pd.to_datetime(df["date_slot"], format="mixed")
    for c in ("doctor_name", "specialization"):
        df[c] = df[c].str.lower().str.strip()
    df["is_available"] = df["is_available"].astype(str).str.upper().eq("TRUE")
    df["patient_to_attend"] = df["patient_to_attend"].str.replace(r"\.0$", "", regex=True)
    if shift_to_future:   # sample data is old: move it forward by whole weeks
        days = (datetime.now() - df["date_slot"].min()).days
        if days >= 0:
            df["date_slot"] += pd.Timedelta(weeks=days // 7 + 1)
    return df


def load():
    if engine.dialect.name == "mysql":
        sql = (ROOT / "database/schema.sql").read_text()
        table = sql[sql.index("CREATE TABLE"):].rstrip().rstrip(";")
        with engine.begin() as con:
            con.execute(text(table))
            if con.execute(text("SELECT COUNT(*) FROM appointments")).scalar():
                return print("Table already has data, nothing loaded.")
    df = read_csv()
    df.to_sql("appointments", engine, if_exists="append", index=False)
    print(f"Loaded {len(df)} rows.")


if __name__ == "__main__":
    load()
