import random
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from .database import Base, engine, SessionLocal
from .models import AffectedArea, Alert, ConsumptionHistory, Resource, User


AREA_DATA = [
    ("Northbank District", "Flood", 12500, "Critical"),
    ("Riverstone Ward", "Flood", 8200, "High"),
    ("East Ridge", "Earthquake", 15300, "Critical"),
    ("Pine Valley", "Landslide", 6400, "Moderate"),
    ("Coastal Hills", "Cyclone", 9800, "High"),
]

RESOURCE_DATA = [
    ("Rice & Dry Food", "Food", "kg", 420, 180),
    ("Drinking Water", "Drinking Water", "litres", 1100, 520),
    ("Emergency Medicines", "Medicines", "kits", 75, 42),
    ("Relief Blankets", "Blankets", "pieces", 480, 125),
    ("Safety Clothing", "Clothing", "sets", 320, 95),
    ("Emergency Supply Kits", "Emergency Kits", "kits", 210, 78),
]


def seed_database():
    Base.metadata.create_all(bind=engine)
    db: Session = SessionLocal()
    try:
        if db.query(Resource).first():
            return

        db.add(User(username="admin", password_hint="Simulated login", role="Administrator"))
        areas = [AffectedArea(name=n, disaster_type=d, affected_population=p, severity_level=s)
                 for n, d, p, s in AREA_DATA]
        db.add_all(areas)
        db.flush()

        random.seed(42)
        resources = []
        for index, area in enumerate(areas):
            for name, category, unit, qty, consumption in RESOURCE_DATA:
                scarcity = [0.25, 0.55, 0.85, 1.25, 1.7][(index + RESOURCE_DATA.index((name, category, unit, qty, consumption))) % 5]
                quantity = round(qty * scarcity * (0.8 + index * 0.08), 1)
                resource = Resource(
                    name=name,
                    category=category,
                    area_id=area.id,
                    available_quantity=quantity,
                    unit=unit,
                    daily_consumption=round(consumption * (0.7 + random.random() * 0.7), 1),
                    last_updated=datetime.utcnow(),
                )
                resources.append(resource)
        db.add_all(resources)
        db.flush()

        severity_factor = {"Critical": 1.35, "High": 1.18, "Moderate": 1.0}
        category_factor = {
            "Food": 1.0, "Drinking Water": 1.45, "Medicines": 0.38,
            "Blankets": 0.65, "Clothing": 0.52, "Emergency Kits": 0.46,
        }
        for area in areas:
            for resource in (r for r in resources if r.area_id == area.id):
                for day in range(21):
                    previous = resource.daily_consumption * (0.85 + random.random() * 0.3)
                    demand = previous * severity_factor[area.severity_level] * category_factor[resource.category]
                    db.add(ConsumptionHistory(
                        resource_id=resource.id,
                        area_id=area.id,
                        category=resource.category,
                        affected_population=area.affected_population,
                        historical_consumption=round(demand, 2),
                        previous_demand=round(previous, 2),
                        severity_level=area.severity_level,
                        days_after_disaster=day,
                        recorded_date=datetime.utcnow() - timedelta(days=21-day),
                    ))

        db.commit()
    finally:
        db.close()

