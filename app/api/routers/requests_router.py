from fastapi import APIRouter, BackgroundTasks, Depends

from app.api.deps import get_appointment_service, get_confirmation_service
from app.schemas.request_schemas import CancelIn, ConfirmIn, CreateRequestIn, RescheduleIn
from app.services.appointment_service import AppointmentService
from app.services.confirmation_service import ConfirmationService
from app.services.notification.notifier_listener import notify_confirmed

router = APIRouter(prefix="/api/requests", tags=["requests"])


def _serialize(request) -> dict:
    return {
        "id": request.id,
        "status": request.status,
        "version": request.version,
        "requested_start_at": request.requested_start_at,
    }


@router.post("")
def create_request(body: CreateRequestIn, service: AppointmentService = Depends(get_appointment_service)):
    request = service.create_request(**body.model_dump())
    return _serialize(request)


@router.post("/{request_id}/cancel")
def cancel_request(request_id: int, body: CancelIn,
                    service: AppointmentService = Depends(get_appointment_service)):
    request = service.cancel(request_id=request_id, expected_version=body.expected_version, actor_id=body.actor_id)
    return _serialize(request)


@router.post("/{request_id}/confirm")
def confirm_request(request_id: int, body: ConfirmIn, background_tasks: BackgroundTasks,
                     service: ConfirmationService = Depends(get_confirmation_service)):
    result = service.confirm(request_id=request_id, expected_version=body.expected_version, actor_id=body.actor_id)
    # Scheduled only after the confirm transaction has committed - never on the
    # critical path, never able to affect whether this response is a success (Problem 3).
    background_tasks.add_task(notify_confirmed, result.request_id)
    return {
        "request_id": result.request_id,
        "appointment_id": result.appointment_id,
        "auto_cancelled_request_ids": result.auto_cancelled_request_ids,
    }


@router.post("/{request_id}/reschedule")
def reschedule_request(request_id: int, body: RescheduleIn,
                        service: ConfirmationService = Depends(get_confirmation_service)):
    request = service.reschedule(
        request_id=request_id, expected_version=body.expected_version,
        new_start_at=body.new_start_at, actor_id=body.actor_id,
    )
    return _serialize(request)


@router.get("/{request_id}/history")
def get_history(request_id: int, service: AppointmentService = Depends(get_appointment_service)):
    return service.get_history(request_id)
