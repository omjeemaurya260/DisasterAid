from pathlib import Path
import joblib
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.model_selection import train_test_split

from backend.database import Base, engine, SessionLocal
from backend.models import ConsumptionHistory
from backend.seed import seed_database
from ml.preprocessing import feature_row


MODEL_PATH = Path(__file__).resolve().parent / "model.pkl"


def train():
    Base.metadata.create_all(bind=engine)
    seed_database()
    db = SessionLocal()
    try:
        rows = db.query(ConsumptionHistory).all()
        if len(rows) < 20:
            raise RuntimeError("Insufficient training data")
        X = [feature_row(r.category, r.affected_population, r.historical_consumption, r.previous_demand, r.severity_level, r.days_after_disaster) for r in rows]
        y = [r.historical_consumption for r in rows]

        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        model = RandomForestRegressor(n_estimators=100, random_state=42)
        model.fit(X_train, y_train)
        predictions = model.predict(X_test)
        mae = mean_absolute_error(y_test, predictions)
        rmse = np.sqrt(mean_squared_error(y_test, predictions))
        joblib.dump(model, MODEL_PATH)
        return {"mae": round(float(mae), 3), "rmse": round(float(rmse), 3), "training_records": len(rows)}
    finally:
        db.close()


if __name__ == "__main__":
    print(train())
