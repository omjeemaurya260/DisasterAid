import csv
import io
import os
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from .database import Base, engine, get_db
from .models import Alert, AffectedArea, ConsumptionHistory, Prediction, Resource
from .schemas import AreaCreate, ResourceCreate, ResourceUpdate
from .seed import seed_database
from ml.predict import generate_predictions


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    seed_database()
    yield


app = FastAPI(title="DisasterAid AI API", version="1.0.0", lifespan=lifespan)
allowed_origins = [
    origin.strip().rstrip("/")
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "connected", "simulated": True}


@app.get("/api/dashboard")
def dashboard(db: Session = Depends(get_db)):
    resources = db.query(Resource).all()
    areas = db.query(AffectedArea).all()
    predictions = db.query(Prediction).all()
    alerts = db.query(Alert).filter(Alert.status != "Reviewed").order_by(Alert.generated_date.desc()).limit(8).all()

    available = sum(r.available_quantity for r in resources)
    demand = sum(p.predicted_demand for p in predictions) if predictions else sum(r.daily_consumption * 7 for r in resources)
    gap = sum(max(p.resource_gap, 0) for p in predictions) if predictions else sum(max(r.daily_consumption * 7 - r.available_quantity, 0) for r in resources)
    critical = sum(1 for p in predictions if p.shortage_status == "CRITICAL") if predictions else sum(1 for r in resources if r.available_quantity < r.daily_consumption * 3)

    return {
        "simulated": True,
        "total_resources": round(available, 1),
        "predicted_demand": round(demand, 1),
        "resource_shortages": round(gap, 1),
        "affected_areas": len(areas),
        "critical_resources": critical,
        "availability_percentage": round((available / demand * 100) if demand else 100, 1),
        "alerts": [
            {
                "id": a.id, "severity": a.severity, "status": a.status,
                "message": a.message, "shortage_quantity": a.shortage_quantity,
                "generated_date": a.generated_date.isoformat(),
            } for a in alerts
        ],
    }


@app.get("/api/resources")
def list_resources(search: str = "", category: str = "", area_id: int | None = None, db: Session = Depends(get_db)):
    query = db.query(Resource)
    if search:
        query = query.filter(Resource.name.ilike(f"%{search}%"))
    if category:
        query = query.filter(Resource.category == category)
    if area_id:
        query = query.filter(Resource.area_id == area_id)
    resources = query.all()
    return [
        {
            "id": r.id, "name": r.name, "category": r.category,
            "area_id": r.area_id, "area_name": r.area.name,
            "available_quantity": r.available_quantity, "unit": r.unit,
            "daily_consumption": r.daily_consumption,
            "last_updated": r.last_updated.isoformat(),
        } for r in resources
    ]


@app.post("/api/resources", status_code=201)
def create_resource(payload: ResourceCreate, db: Session = Depends(get_db)):
    if not db.query(AffectedArea).filter(AffectedArea.id == payload.area_id).first():
        raise HTTPException(404, "Affected area not found")
    resource = Resource(**payload.model_dump(), last_updated=datetime.utcnow())
    db.add(resource)
    db.commit()
    db.refresh(resource)
    return {"id": resource.id, "message": "Resource created"}


@app.put("/api/resources/{resource_id}")
def update_resource(resource_id: int, payload: ResourceUpdate, db: Session = Depends(get_db)):
    resource = db.query(Resource).filter(Resource.id == resource_id).first()
    if not resource:
        raise HTTPException(404, "Resource not found")
    changes = payload.model_dump(exclude_unset=True)
    if "area_id" in changes and not db.query(AffectedArea).filter(AffectedArea.id == changes["area_id"]).first():
        raise HTTPException(404, "Affected area not found")
    for key, value in changes.items():
        setattr(resource, key, value)
    resource.last_updated = datetime.utcnow()
    db.commit()
    db.refresh(resource)
    return {"id": resource.id, "message": "Resource updated"}


@app.delete("/api/resources/{resource_id}", status_code=204)
def delete_resource(resource_id: int, db: Session = Depends(get_db)):
    resource = db.query(Resource).filter(Resource.id == resource_id).first()
    if not resource:
        raise HTTPException(404, "Resource not found")
    db.delete(resource)
    db.commit()
    return None


@app.get("/api/areas")
def list_areas(db: Session = Depends(get_db)):
    areas = db.query(AffectedArea).all()
    return [
        {
            "id": a.id, "name": a.name, "disaster_type": a.disaster_type,
            "affected_population": a.affected_population, "severity_level": a.severity_level,
            "resource_count": len(a.resources),
        } for a in areas
    ]


@app.post("/api/areas", status_code=201)
def create_area(payload: AreaCreate, db: Session = Depends(get_db)):
    if payload.disaster_type not in {"Flood", "Earthquake", "Cyclone", "Landslide"}:
        raise HTTPException(422, "Invalid disaster type")
    if payload.severity_level not in {"Low", "Moderate", "High", "Critical"}:
        raise HTTPException(422, "Invalid severity level")
    area = AffectedArea(**payload.model_dump())
    db.add(area)
    db.commit()
    db.refresh(area)
    return {"id": area.id, "message": "Affected area created"}


@app.get("/api/predictions")
def get_predictions(db: Session = Depends(get_db)):
    predictions = db.query(Prediction).order_by(Prediction.generated_date.desc()).all()
    if not predictions:
        return []
    seen = set()
    latest = []
    for p in predictions:
        if p.resource_id not in seen:
            seen.add(p.resource_id)
            latest.append(p)
    return [
        {
            "id": p.id,
            "resource_id": p.resource_id,
            "resource_name": db.query(Resource).filter(Resource.id == p.resource_id).first().name,
            "area_name": db.query(AffectedArea).filter(AffectedArea.id == p.area_id).first().name,
            "predicted_demand": p.predicted_demand,
            "available_stock": p.available_stock,
            "resource_gap": p.resource_gap,
            "coverage_days": p.coverage_days,
            "shortage_status": p.shortage_status,
            "generated_date": p.generated_date.isoformat(),
        } for p in latest
    ]


@app.post("/api/predictions/generate")
def generate_prediction(db: Session = Depends(get_db)):
    count = generate_predictions(db)
    return {"message": "Predictions generated", "predictions_generated": count, "simulated": True}


@app.get("/api/alerts")
def list_alerts(db: Session = Depends(get_db)):
    alerts = db.query(Alert).order_by(Alert.generated_date.desc()).all()
    return [
        {
            "id": a.id,
            "resource_name": db.query(Resource).filter(Resource.id == a.resource_id).first().name,
            "area_name": db.query(AffectedArea).filter(AffectedArea.id == a.area_id).first().name,
            "shortage_quantity": a.shortage_quantity,
            "severity": a.severity,
            "status": a.status,
            "message": a.message,
            "generated_date": a.generated_date.isoformat(),
        } for a in alerts
    ]


@app.put("/api/alerts/{alert_id}/review")
def review_alert(alert_id: int, db: Session = Depends(get_db)):
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(404, "Alert not found")
    alert.status = "Reviewed"
    db.commit()
    return {"message": "Alert reviewed", "id": alert.id}


@app.get("/api/analytics")
def analytics(db: Session = Depends(get_db)):
    resources = db.query(Resource).all()
    areas = db.query(AffectedArea).all()
    predictions = db.query(Prediction).all()
    history = db.query(ConsumptionHistory).order_by(ConsumptionHistory.recorded_date).all()

    trend = {}
    for row in history[-120:]:
        day = row.recorded_date.strftime("%Y-%m-%d")
        trend[day] = trend.get(day, 0) + row.historical_consumption

    area_shortages = []
    for area in areas:
        gap = sum(p.resource_gap for p in predictions if p.area_id == area.id)
        area_shortages.append({"name": area.name, "gap": round(gap, 1)})

    categories = {}
    for resource in resources:
        categories[resource.category] = categories.get(resource.category, 0) + resource.available_quantity

    return {
        "simulated": True,
        "consumption_trend": [{"date": d, "consumption": round(v, 1)} for d, v in sorted(trend.items())],
        "area_shortages": area_shortages,
        "resource_distribution": [{"name": k, "value": round(v, 1)} for k, v in categories.items()],
        "resource_comparison": [
            {
                "name": r.name,
                "available": r.available_quantity,
                "demand": next((p.predicted_demand for p in predictions if p.resource_id == r.id), r.daily_consumption * 7),
            } for r in resources
        ],
    }


@app.get("/api/reports/export")
def export_report(db: Session = Depends(get_db)):
    predictions = db.query(Prediction).all()
    if not predictions:
        generate_predictions(db)
        predictions = db.query(Prediction).all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["SIMULATED DATA", "Resource", "Area", "Predicted 7-Day Demand", "Available Stock", "Gap", "Coverage Days", "Status"])
    for p in predictions:
        resource = db.query(Resource).filter(Resource.id == p.resource_id).first()
        area = db.query(AffectedArea).filter(AffectedArea.id == p.area_id).first()
        writer.writerow(["SIMULATED", resource.name, area.name, p.predicted_demand, p.available_stock, p.resource_gap, p.coverage_days, p.shortage_status])
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=disasteraid-resource-gap-report.csv"},
    )
