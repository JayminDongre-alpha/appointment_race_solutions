"""Central mapping from domain exceptions to HTTP responses - one place, not
scattered try/except per router.
"""
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.domain.exceptions import InvalidStateError, NotFoundError, SlotConflictError, StaleWriteError


async def not_found_handler(request: Request, exc: NotFoundError) -> JSONResponse:
    return JSONResponse(status_code=404, content={"error": "not_found", "message": exc.message})


async def stale_write_handler(request: Request, exc: StaleWriteError) -> JSONResponse:
    return JSONResponse(
        status_code=409,
        content={"error": "stale_write", "message": exc.message, "current": exc.current},
    )


async def invalid_state_handler(request: Request, exc: InvalidStateError) -> JSONResponse:
    return JSONResponse(status_code=422, content={"error": "invalid_state", "message": exc.message})


async def slot_conflict_handler(request: Request, exc: SlotConflictError) -> JSONResponse:
    return JSONResponse(status_code=409, content={"error": "slot_conflict", "message": exc.message})


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(NotFoundError, not_found_handler)
    app.add_exception_handler(StaleWriteError, stale_write_handler)
    app.add_exception_handler(InvalidStateError, invalid_state_handler)
    app.add_exception_handler(SlotConflictError, slot_conflict_handler)
