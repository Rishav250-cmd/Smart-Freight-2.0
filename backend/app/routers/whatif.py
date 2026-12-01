"""Scenario analysis endpoint."""

from fastapi import APIRouter

from app.schemas import WhatIfRequest, WhatIfResponse
from app.config import get_settings
from app.services.model_stub import get_ml_engine
from app.services.mock_contracts import load_mock_response
from app.services.routes import get_route

router = APIRouter(tags=["whatif"])


@router.post(
    "/whatif",
    response_model=WhatIfResponse,
    summary="What-if shipment scenarios",
    description="Returns ranked model-based scenarios using the frozen Saksham engine.",
)
async def whatif(request: WhatIfRequest) -> WhatIfResponse:
    """Return model-based what-if scenarios in live mode."""
    if get_settings().use_mock:
        return load_mock_response("whatif.response.json", WhatIfResponse)

    assessment = request.assessment
    mode_map = {
        "Standard Class": "Surface",
        "Second Class": "Surface",
        "First Class": "Air",
        "Same Day": "Air",
    }
    route = await get_route(
        assessment.origin,
        assessment.destination,
        assessment.departure_time,
    )
    record = {
        "Shipment_Mode": mode_map[assessment.shipping_mode],
        "Distance_km": route.distance_km,
        "departure_time": assessment.departure_time.isoformat(),
    }
    engine = get_ml_engine()
    changes = dict(request.changes)
    if "shipping_mode" in changes:
        changes["Shipment_Mode"] = mode_map.get(
            changes["shipping_mode"],
            changes["shipping_mode"],
        )
        changes.pop("shipping_mode", None)
    baseline = engine.assess(record, scheduled_days=assessment.scheduled_days, with_shap=False)
    scenarios = []
    if changes:
        result = engine.whatif(record, changes)
        scenarios.append(
            {
                "name": "requested scenario",
                "delay_pct": result["scenario_pct"],
                "delta_pp": result["delta_pp"],
                "status": result["status"],
                "changes": result["changes"],
            }
        )
    for mode in ("Surface", "Air"):
        if mode != record["Shipment_Mode"]:
            result = engine.whatif(record, {"Shipment_Mode": mode})
            scenarios.append(
                {
                    "name": "safest" if mode == "Air" else "cheapest",
                    "delay_pct": result["scenario_pct"],
                    "delta_pp": result["delta_pp"],
                    "status": result["status"],
                    "changes": {"Shipment_Mode": mode},
                }
            )
    if assessment.scheduled_days < 8:
        result = engine.whatif(record, {"scheduled_days": 8})
        scenarios.append(
            {
                "name": "best risk-adjusted",
                "delay_pct": result["scenario_pct"],
                "delta_pp": result["delta_pp"],
                "status": result["status"],
                "changes": {"scheduled_days": 8},
            }
        )
    scenarios.sort(key=lambda item: item["delay_pct"])
    return WhatIfResponse(
        simulated=True,
        baseline_delay_pct=baseline["delay_pct"],
        scenarios=scenarios,
    )
