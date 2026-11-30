"""DelayLens API: late delivery risk at order time."""
from pathlib import Path
from typing import Optional

import joblib
import pandas as pd
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from model_utils import CATEGORICAL, NUMERIC, explain

ROOT = Path(__file__).resolve().parents[1]
bundle = joblib.load(ROOT / "models" / "model.joblib")
app = FastAPI(title="DelayLens", version="1.0")


class Order(BaseModel):
    """All fields are required. Optional ones may be null."""
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    main_seller_id: str = Field(min_length=1)
    main_seller_state: str = Field(min_length=1)
    customer_state: str = Field(min_length=1)
    main_category: str = Field(min_length=1)
    n_items: int = Field(ge=1)
    n_sellers: int = Field(ge=1)
    total_price: float = Field(ge=0)
    total_freight: float = Field(ge=0)
    total_weight_g: Optional[float] = Field(ge=0)
    total_volume_cm3: Optional[float] = Field(ge=0)
    max_distance_km: Optional[float] = Field(ge=0)
    payment_type: str = Field(min_length=1)
    n_payment_types: Optional[int] = Field(ge=1)
    max_installments: Optional[int] = Field(ge=0)
    payment_value: Optional[float] = Field(ge=0)
    estimated_days: int = Field(ge=0)
    purchase_month: int = Field(ge=1, le=12)
    purchase_weekday: int = Field(ge=0, le=6)
    estimated_month: int = Field(ge=1, le=12)
    estimated_weekday: int = Field(ge=0, le=6)


@app.exception_handler(RequestValidationError)
def invalid_input(request, error):
    details = [{"field": ".".join(str(p) for p in e["loc"][1:]), "message": e["msg"]}
               for e in error.errors()]
    return JSONResponse(status_code=422, content={"error": "invalid input",
                                                  "details": details})


def find_warnings(values):
    warnings = []
    for col in CATEGORICAL:
        if values[col] not in bundle["known"][col]:
            warnings.append(f"unseen value for {col}: treat the result with caution")
    for col in NUMERIC:
        value = values[col]
        if value is None:
            warnings.append(f"missing value for {col}")
            continue
        low, high = bundle["ranges"][col]
        # calendar fields are already limited by validation
        if not col.endswith(("month", "weekday")) and not low <= value <= high:
            warnings.append(f"{col} is outside the training range ({low:g} to {high:g})")
    return warnings


@app.get("/health")
def health():
    return {"status": "ok", "model": bundle["name"]}


@app.post("/predict")
def predict(order: Order):
    values = order.model_dump()
    probability, reasons = explain(bundle, pd.DataFrame([values]))
    return {
        "late_probability": round(probability, 4),
        "late_flag": bool(probability >= bundle["threshold"]),
        "threshold": round(float(bundle["threshold"]), 4),
        "warnings": find_warnings(values),
        "reasons": reasons,
    }