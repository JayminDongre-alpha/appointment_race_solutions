from fastapi import APIRouter, Depends, Query

from app.api.deps import get_appointment_service
from app.services.appointment_service import AppointmentService

router = APIRouter(prefix="/api/appointments", tags=["appointments"])


@router.get("")
def list_appointments(role: str = Query(..., pattern="^(patient|provider)$"), user_id: int = Query(...),
                       service: AppointmentService = Depends(get_appointment_service)):
    return service.list_for_patient(user_id) if role == "patient" else service.list_for_provider(user_id)


@router.get("/notifications")
def list_notifications(limit: int = 20, service: AppointmentService = Depends(get_appointment_service)):
    return service.get_recent_notifications(limit)
