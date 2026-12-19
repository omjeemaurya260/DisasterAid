from pathlib import Path
import joblib
from sqlalchemy.orm import Session

from backend.database import Base, engine
from backend.models import Alert, ConsumptionHistory, Prediction, Resource
from .preprocessing import feature_row


MODEL_PATH = Path(__file__).resolve().parent / "model.pkl"


def load_model():
    if MODEL_PATH.exists():
        try:
            return joblib.load(MODEL_PATH)
        except Exception:
            return None
    return None


def generate_predictions(db: Session):
    model = load_model()
    resources = db.query(Resource).all()
    db.query(Prediction).delete()
    db.query(Alert).delete()

    for resource in resources:
        history = (
            db.query(ConsumptionHistory)
            .filter(ConsumptionHistory.resource_id == resource.id)
            .order_by(ConsumptionHistory.recorded_date.desc())
            .first()
        )
        area = resource.area
        if history:
            row = feature_row(
                resource.category,
                area.affected_population,
                resource.daily_consumption,
                history.previous_demand,
                area.severity_level,
                7,
            )
        else:
            row = feature_row(resource.category, area.affected_population, resource.daily_consumption, resource.daily_consumption, area.severity_level, 7)

        if model is not None:
            demand = max(float(model.predict([row])[0]) * 7, 0)
        else:
            severity_multiplier = {"Low": 0.9, "Moderate": 1.0, "High": 1.18, "Critical": 1.35}.get(area.severity_level, 1.0)
            demand = max(resource.daily_consumption * 7 * severity_multiplier, 0)

        gap = max(demand - resource.available_quantity, 0)
        safety_threshold = demand * 1.1
        if resource.available_quantity < demand:
            status = "CRITICAL"
        elif resource.available_quantity < safety_threshold:
            status = "LOW"
        else:
            status = "ADEQUATE"
        coverage = resource.available_quantity / (demand / 7) if demand > 0 else 999

        prediction = Prediction(
            resource_id=resource.id,
            area_id=area.id,
            predicted_demand=round(demand, 2),
            available_stock=round(resource.available_quantity, 2),
            resource_gap=round(gap, 2),
            coverage_days=round(min(coverage, 999), 1),
            shortage_status=status,
        )
        db.add(prediction)

        if status != "ADEQUATE":
            severity = "CRITICAL" if status == "CRITICAL" else "WARNING"
            message = f"{resource.name} shortage may require replenishment in {area.name}."
            db.add(Alert(
                resource_id=resource.id,
                area_id=area.id,
                shortage_quantity=round(gap if gap > 0 else demand * 0.1, 2),
                severity=severity,
                status="Unreviewed",
                message=message,
            ))
    db.commit()
    return len(resources)
