from pydantic import BaseModel, Field


class ResourceCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    category: str
    area_id: int
    available_quantity: float = Field(ge=0)
    unit: str = Field(min_length=1, max_length=30)
    daily_consumption: float = Field(ge=0)


class ResourceUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    category: str | None = None
    area_id: int | None = None
    available_quantity: float | None = Field(default=None, ge=0)
    unit: str | None = Field(default=None, min_length=1, max_length=30)
    daily_consumption: float | None = Field(default=None, ge=0)


class AreaCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    disaster_type: str
    affected_population: int = Field(gt=0)
    severity_level: str

