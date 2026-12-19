from datetime import datetime

from sqlalchemy import Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(80), unique=True)
    password_hint: Mapped[str] = mapped_column(String(80), default="Simulated login")
    role: Mapped[str] = mapped_column(String(40), default="Administrator")


class AffectedArea(Base):
    __tablename__ = "affected_areas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    disaster_type: Mapped[str] = mapped_column(String(40))
    affected_population: Mapped[int] = mapped_column(Integer)
    severity_level: Mapped[str] = mapped_column(String(20))
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)

    resources = relationship("Resource", back_populates="area")


class Resource(Base):
    __tablename__ = "resources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    category: Mapped[str] = mapped_column(String(40))
    area_id: Mapped[int] = mapped_column(ForeignKey("affected_areas.id"))
    available_quantity: Mapped[float] = mapped_column(Float)
    unit: Mapped[str] = mapped_column(String(30))
    daily_consumption: Mapped[float] = mapped_column(Float)
    last_updated: Mapped[datetime] = mapped_column(default=datetime.utcnow)

    area = relationship("AffectedArea", back_populates="resources")


class ConsumptionHistory(Base):
    __tablename__ = "consumption_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    resource_id: Mapped[int] = mapped_column(ForeignKey("resources.id"))
    area_id: Mapped[int] = mapped_column(ForeignKey("affected_areas.id"))
    category: Mapped[str] = mapped_column(String(40))
    affected_population: Mapped[int] = mapped_column(Integer)
    historical_consumption: Mapped[float] = mapped_column(Float)
    previous_demand: Mapped[float] = mapped_column(Float)
    severity_level: Mapped[str] = mapped_column(String(20))
    days_after_disaster: Mapped[int] = mapped_column(Integer)
    recorded_date: Mapped[datetime] = mapped_column(default=datetime.utcnow)


class Prediction(Base):
    __tablename__ = "predictions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    resource_id: Mapped[int] = mapped_column(ForeignKey("resources.id"))
    area_id: Mapped[int] = mapped_column(ForeignKey("affected_areas.id"))
    predicted_demand: Mapped[float] = mapped_column(Float)
    available_stock: Mapped[float] = mapped_column(Float)
    resource_gap: Mapped[float] = mapped_column(Float)
    coverage_days: Mapped[float] = mapped_column(Float)
    shortage_status: Mapped[str] = mapped_column(String(20))
    generated_date: Mapped[datetime] = mapped_column(default=datetime.utcnow)


class Alert(Base):
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    resource_id: Mapped[int] = mapped_column(ForeignKey("resources.id"))
    area_id: Mapped[int] = mapped_column(ForeignKey("affected_areas.id"))
    shortage_quantity: Mapped[float] = mapped_column(Float)
    severity: Mapped[str] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(20), default="Unreviewed")
    generated_date: Mapped[datetime] = mapped_column(default=datetime.utcnow)
    message: Mapped[str] = mapped_column(Text)

