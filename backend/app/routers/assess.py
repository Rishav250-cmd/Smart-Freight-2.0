"""Shipment delay risk assessment endpoints."""

from fastapi import APIRouter

from app.config import get_settings
from app.schemas import AssessRequest, AssessResponse, Breakdown
from app.services.mock_contracts import load_mock_response
from app.services.model_stub import predict_assessment
from app.services.routes import get_route
from app.services.weather import get_route_weather

router = APIRouter(tags=["assessment"])
@router.post(
    "/assess",
    response_model=AssessResponse,
    summary="Shipment delay risk assessment",
    description=(
        "USE_MOCK=true returns the checked-in contract example. Real mode uses route and weather "
        "services with the frozen Saksham XGBoost model and rule-based context layer."
    ),
)
async def assess_shipment(request: AssessRequest) -> AssessResponse:
    """Assess shipment risk using a fixture or the available live signals."""
    if get_settings().use_mock:
        return load_mock_response("assess.response.json", AssessResponse)

    route = await get_route(
        request.origin,
        request.destination,
        request.departure_time,
    )
    try:
        weather_points = await get_route_weather(
            route.polyline,
            request.departure_time,
            route.traffic_min,
        )
    except Exception:
        weather_points = []

    ml_context = [
        {
            "weather_code": (
                point.weather_code
                if point.weather_code is not None
                else 95 if point.severity >= 0.75 else 63 if point.severity >= 0.4 else 0
            ),
            "precipitation_mm": point.precipitation_mm or 0,
            "wind_gusts_kmh": point.wind_gusts_kmh or 0,
        }
        for point in weather_points
    ]
    prediction = predict_assessment(
        request,
        distance_km=route.distance_km,
        weather_points=ml_context,
        traffic_ratio=route.traffic_ratio,
    )
    breakdown = prediction["breakdown_pp"]
    shap_top5 = [
        {
            "feature": factor["label"],
            "impact": factor["shap_log_odds"],
        }
        for factor in prediction["shap_top5"]
    ]
    return AssessResponse(
        delay_pct=prediction["delay_pct"],
        status=prediction["status"],
        expected_delay_hours=prediction["expected_delay_hours_if_late"],
        breakdown=Breakdown(
            base=breakdown["base"],
            weather=breakdown["weather"],
            traffic=breakdown["traffic"],
            news=breakdown["news"],
        ),
        route=route,
        weather_points=weather_points,
        shap_top5=shap_top5,
        signals_available={
            "route_traffic": route.source == "google",
            "weather": bool(weather_points),
            "news": False,
        },
    )
