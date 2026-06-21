import pandas as pd
import json

from database import SessionLocal
from models import ExceptionRecord

CSV_FILE = "sample_data/exception_registry.csv"

df = pd.read_csv(CSV_FILE)

db = SessionLocal()

count = 0

for _, row in df.iterrows():

    exc_id = str(row["exception_id"])

    existing = (
        db.query(ExceptionRecord)
        .filter(
            ExceptionRecord.exception_id == exc_id
        )
        .first()
    )

    if existing:
        continue

    record = ExceptionRecord(
        exception_id=exc_id,

        requester=str(
            row.get("requester", "")
        ),

        department=str(
            row.get("department", "")
        ),

        type=str(
            row.get("type", "")
        ),

        justification=str(
            row.get("justification", "")
        ),

        status=str(
            row.get("status", "")
        ),

        risk_level=str(
            row.get("risk_level", "")
        ),

        final_priority=str(
            row.get("final_priority", "")
        ),

        ensemble_score=float(
            row.get("ensemble_score", 0)
        ),

        start_date=pd.to_datetime(
            row.get("start_date")
        ).date()
        if pd.notna(
            row.get("start_date")
        )
        else None,

        end_date=pd.to_datetime(
            row.get("end_date")
        ).date()
        if pd.notna(
            row.get("end_date")
        )
        else None,

        workflow_history="[]"
    )

    db.add(record)

    count += 1

db.commit()

print(
    f"Imported {count} records"
)   