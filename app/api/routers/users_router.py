from fastapi import APIRouter, Depends, Query

from app.api.deps import get_user_service
from app.services.user_service import UserService

router = APIRouter(prefix="/api/users", tags=["users"])


@router.get("")
def list_users(role: str = Query(..., pattern="^(patient|provider)$"),
               service: UserService = Depends(get_user_service)):
    users = service.list_patients() if role == "patient" else service.list_providers()
    return [{"id": u.id, "name": u.name, "contact": u.contact} for u in users]
