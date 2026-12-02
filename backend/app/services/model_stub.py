"""Saksham ML engine adapter for FastAPI assessments."""

from functools import lru_cache
from pathlib import Path

from app.ml.predict import Engine
from app.schemas import AssessRequest

_MODE_MAP = {
    "Standard Class": "Surface",
    "Second Class": "Surface",
    "First Class": "Air",
    "Same Day": "Air",
}


@lru_cache(maxsize=1)
def get_ml_engine() -> Engine:
    model_dir = Path(__file__).resolve().parents[1] / "ml" / "models"
    return Engine(str(model_dir))


def predict_assessment(
    request: AssessRequest,
    distance_km: float,
    weather_points: list[dict],
    traffic_ratio: float,
) -> dict:
    """Map the public API contract to the trained India model."""
    record = {
        "Shipment_Mode": _MODE_MAP[request.shipping_mode],
        "Distance_km": distance_km,
        "departure_time": request.departure_time.isoformat(),
        "Weight_kg": None,
    }
    return get_ml_engine().assess(
        record,
        weather_points=weather_points,
        traffic={"ratio": traffic_ratio},
        news={"severity": "none"},
        scheduled_days=request.scheduled_days,
        with_shap=True,
        product={"department": request.department},
    )
