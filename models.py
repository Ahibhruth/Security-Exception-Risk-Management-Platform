# models.py
from sqlalchemy.orm import declarative_base
from sqlalchemy import (
    Column,
    String,
    Text,
    Date,
    Float,
    Integer  # Added Integer here
)

Base = declarative_base()

class ExceptionRecord(Base):
    __tablename__ = "exceptions"

    exception_id = Column(String, primary_key=True)
    requester = Column(String)
    department = Column(String)
    renewal_count = Column(Integer, default=0) # Included
    requester_email = Column(String)
    type = Column(String)
    justification = Column(Text)
    status = Column(String)
    risk_level = Column(String)
    final_priority = Column(String)
    ensemble_score = Column(Float)
    start_date = Column(Date)
    end_date = Column(Date)
    workflow_history = Column(Text)
    email_alert_sent = Column(String, default="NO")