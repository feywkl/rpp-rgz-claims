import secrets
import uuid
from datetime import date, datetime, timezone
from typing import Annotated

from fastapi import Depends, FastAPI, Header, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.db import engine, get_session
from app.errors import AppError, Forbidden, NotFound
from app.models import Claim, ClaimHistory
from app.schemas import (
    ActionRequest,
    ActionsOut,
    ClaimCreate,
    ClaimList,
    ClaimOut,
    HistoryOut,
)
from app.states import ROLES, get_state

app = FastAPI(title="Рекламации поставщикам")

SessionDep = Annotated[Session, Depends(get_session)]
RoleHeader = Annotated[str | None, Header(alias="X-Role")]
ActorHeader = Annotated[str | None, Header(alias="X-Actor")]


def error_response(status_code: int, error: str, detail) -> JSONResponse:
    return JSONResponse(status_code=status_code, content={"error": error, "detail": detail})


@app.exception_handler(AppError)
def app_error_handler(request: Request, exc: AppError):
    return error_response(exc.status_code, exc.error, exc.detail)


@app.exception_handler(RequestValidationError)
def validation_error_handler(request: Request, exc: RequestValidationError):
    detail = "; ".join(
        f"{'.'.join(str(p) for p in err['loc'])}: {err['msg']}" for err in exc.errors()
    )
    return error_response(422, "validation_error", detail)


@app.exception_handler(StarletteHTTPException)
def http_error_handler(request: Request, exc: StarletteHTTPException):
    return error_response(exc.status_code, "http_error", str(exc.detail))


def check_role(role: str | None) -> str:
    if role not in ROLES:
        raise Forbidden(f"Заголовок X-Role должен быть одним из: {', '.join(ROLES)}")
    return role


def load_claim(session: Session, claim_id: uuid.UUID, lock: bool = False) -> Claim:
    claim = session.get(Claim, claim_id, with_for_update=lock)
    if claim is None:
        raise NotFound(f"Рекламация {claim_id} не найдена")
    return claim


def new_number() -> str:
    return f"RC-{date.today():%Y%m%d}-{secrets.token_hex(3).upper()}"


@app.post("/api/v1/claims", response_model=ClaimOut, status_code=201)
def create_claim(body: ClaimCreate, session: SessionDep, x_role: RoleHeader = None,
                 x_actor: ActorHeader = None):
    role = check_role(x_role)
    if role != "quality":
        raise Forbidden("Создавать рекламацию может только отдел качества")
    claim = Claim(number=new_number(), status="draft", **body.model_dump(exclude={"comment"}))
    session.add(claim)
    session.flush()
    session.add(ClaimHistory(
        claim_id=claim.id, action="create", from_status=None, to_status="draft",
        actor_role=role, actor=x_actor or "unknown", comment=body.comment,
    ))
    session.commit()
    return claim


@app.get("/api/v1/claims/{claim_id}", response_model=ClaimOut)
def get_claim(claim_id: uuid.UUID, session: SessionDep):
    return load_claim(session, claim_id)


@app.get("/api/v1/claims", response_model=ClaimList)
def list_claims(
    session: SessionDep,
    status: Annotated[list[str] | None, Query()] = None,
    created_from: datetime | None = None,
    created_to: datetime | None = None,
    supplier_name: str | None = None,
    defect_type: str | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    filters = []
    if status:
        filters.append(Claim.status.in_(status))
    if created_from:
        filters.append(Claim.created_at >= created_from)
    if created_to:
        filters.append(Claim.created_at <= created_to)
    if supplier_name:
        filters.append(Claim.supplier_name.ilike(f"%{supplier_name}%"))
    if defect_type:
        filters.append(Claim.defect_type == defect_type)
    total = session.scalar(select(func.count()).select_from(Claim).where(*filters))
    items = session.scalars(
        select(Claim).where(*filters).order_by(Claim.created_at.desc()).limit(limit).offset(offset)
    ).all()
    return {"items": items, "total": total}


@app.get("/api/v1/claims/{claim_id}/actions", response_model=ActionsOut)
def list_actions(claim_id: uuid.UUID, session: SessionDep, x_role: RoleHeader = None):
    role = check_role(x_role)
    claim = load_claim(session, claim_id)
    actions = get_state(claim.status).available_actions(role)
    return {"status": claim.status, "role": role, "actions": actions}


@app.post("/api/v1/claims/{claim_id}/actions/{action}", response_model=ClaimOut)
def do_action(claim_id: uuid.UUID, action: str, session: SessionDep,
              body: ActionRequest | None = None, x_role: RoleHeader = None,
              x_actor: ActorHeader = None):
    role = check_role(x_role)
    data = body or ActionRequest()
    claim = load_claim(session, claim_id, lock=True)
    old_status = claim.status
    new_status = get_state(old_status).handle(claim, action, role, data)
    claim.status = new_status
    claim.updated_at = datetime.now(timezone.utc)
    session.add(ClaimHistory(
        claim_id=claim.id, action=action, from_status=old_status, to_status=new_status,
        actor_role=role, actor=x_actor or "unknown", comment=data.comment,
    ))
    session.commit()
    return claim


@app.get("/api/v1/claims/{claim_id}/history", response_model=list[HistoryOut])
def get_history(claim_id: uuid.UUID, session: SessionDep):
    load_claim(session, claim_id)
    return session.scalars(
        select(ClaimHistory).where(ClaimHistory.claim_id == claim_id).order_by(ClaimHistory.id)
    ).all()


@app.get("/health")
def health():
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        return error_response(503, "db_unavailable", "База данных недоступна")
    return {"status": "ok", "db": "ok"}
