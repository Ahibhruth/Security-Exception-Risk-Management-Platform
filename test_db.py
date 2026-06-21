from database import SessionLocal
from models import ExceptionRecord

db = SessionLocal()

record = ExceptionRecord(
    exception_id="TEST001",
    requester="Ahibhruth",
    department="IT",
    status="ACTIVE",
    risk_level="HIGH"
)

db.add(record)
db.commit()

print("Inserted Successfully")