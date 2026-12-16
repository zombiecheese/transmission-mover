from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from app import crud
from app.db import get_session
from app.runtime import worker
from app.schemas import MoveLogOut, TransferProgressOut

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["activity"])


@router.post("/run-once")
def run_once() -> dict[str, bool]:
    worker.run_once()
    return {"ok": True}


@router.post("/transfer/torrent/{torrent_id}")
def transfer_torrent_now(torrent_id: int) -> dict[str, bool | str]:
    result = worker.run_torrent_now(torrent_id)
    # The worker's text can carry an exception message or a filesystem path, so it is logged rather than returned;
    # the client gets a fixed string either way (this is what keeps CodeQL's stack-trace-exposure closed).
    logger.info("Transfer request for torrent %s: ok=%s %s", torrent_id, result.get("ok"), result.get("message"))
    if not result.get("ok"):
        raise HTTPException(status_code=400, detail="Transfer failed")
    return {"ok": True, "message": "Transfer completed"}


@router.get("/logs", response_model=list[MoveLogOut])
def get_logs(limit: int = 100, session: Session = Depends(get_session)) -> list[MoveLogOut]:
    if limit < 1 or limit > 1000:
        raise HTTPException(status_code=400, detail="limit must be between 1 and 1000")
    return [MoveLogOut.model_validate(log.model_dump()) for log in crud.list_logs(session, limit=limit)]


@router.delete("/logs")
def clear_logs(session: Session = Depends(get_session)) -> dict[str, int]:
    deleted = crud.clear_logs(session)
    return {"deleted": deleted}


@router.get("/transfers/active", response_model=list[TransferProgressOut])
def get_active_transfers() -> list[TransferProgressOut]:
    return [TransferProgressOut.model_validate(item) for item in worker.get_active_transfers()]
