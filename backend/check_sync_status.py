"""Быстрая проверка статуса синхронизации"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from app.database import get_db, init_db
from app.models.amo_event import AmoEvent
from sqlalchemy import func, distinct
from datetime import datetime

init_db()
db = next(get_db())

events_count = db.query(func.count(AmoEvent.id)).scalar()
leads_count = db.query(func.count(distinct(AmoEvent.lead_id))).filter(AmoEvent.lead_id.isnot(None)).scalar()

earliest = db.query(AmoEvent).order_by(AmoEvent.date_created.asc()).first()
latest = db.query(AmoEvent).order_by(AmoEvent.date_created.desc()).first()

print(f"Events: {events_count:,}")
print(f"Leads: {leads_count:,}")
if earliest:
    print(f"Earliest: {earliest.date_created}")
if latest:
    print(f"Latest: {latest.date_created}")

db.close()

