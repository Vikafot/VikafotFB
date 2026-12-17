from datetime import datetime, timezone
from typing import Annotated
from uuid import UUID, uuid4
from fastapi import Depends, FastAPI, Header, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import func, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException
from app.database import get_db
from app.models import Application, History, STATUSES
from app.schemas import ActionInput, ActionsOut, ApplicationList, ApplicationOut, CreateApplication, HealthOut, HistoryOut
from app.states import DomainError, STATES

app = FastAPI(title='Приёмная комиссия вуза', version='1.0.0')
ROOT = '/api/v1/applications'
DB = Annotated[Session, Depends(get_db)]
Role = Annotated[str, Header(alias='X-Role', min_length=1, max_length=30)]
Actor = Annotated[str, Header(alias='X-Actor', min_length=1, max_length=200)]

@app.exception_handler(DomainError)
async def domain_error(request: Request, exc: DomainError):
    return JSONResponse(status_code=exc.status, content={'error': exc.code, 'detail': exc.detail})

@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    return JSONResponse(status_code=422, content={'error': 'validation_error', 'detail': '; '.join(str(e['msg']) for e in exc.errors())})

@app.exception_handler(HTTPException)
async def http_error(request: Request, exc: HTTPException):
    return JSONResponse(status_code=exc.status_code, content={'error': 'http_error', 'detail': str(exc.detail)})

@app.exception_handler(SQLAlchemyError)
async def database_error(request: Request, exc: SQLAlchemyError):
    return JSONResponse(status_code=503, content={'error': 'database_error', 'detail': 'Ошибка базы данных'})


def get_item(db, id, lock=False):
    query = select(Application).where(Application.id == id)
    if lock:
        query = query.with_for_update()
    item = db.scalar(query)
    if item is None:
        raise DomainError(404, 'not_found', 'Заявление не найдено')
    return item


def record(db, item, action, old, role, actor, comment=None):
    db.add(History(application_id=item.id, action=action, from_status=old, to_status=item.status, actor_role=role, actor=actor, comment=comment))


@app.post(ROOT, response_model=ApplicationOut, status_code=201)
def create(data: CreateApplication, db: DB, role: Role, actor: Actor):
    if role != 'applicant':
        raise DomainError(403, 'forbidden', 'Создать заявление может абитуриент')
    uid = uuid4()
    with db.begin():
        item = Application(id=uid, number=f'APP-{uid.hex.upper()}', status='draft', **data.model_dump())
        db.add(item)
        db.flush()
        record(db, item, 'create', None, role, actor)
    return item


@app.get(ROOT, response_model=ApplicationList)
def listing(db: DB, status: Annotated[list[str] | None, Query()] = None, created_from: datetime | None = None, created_to: datetime | None = None, program: str | None = None, limit: Annotated[int, Query(ge=1, le=100)] = 20, offset: Annotated[int, Query(ge=0)] = 0):
    conditions = []
    if status:
        if not set(status).issubset(STATUSES):
            raise DomainError(422, 'invalid_status', 'Неизвестный статус')
        conditions.append(Application.status.in_(status))
    if created_from:
        conditions.append(Application.created_at >= created_from)
    if created_to:
        conditions.append(Application.created_at <= created_to)
    if program:
        conditions.append(Application.program == program)
    total = db.scalar(select(func.count()).select_from(Application).where(*conditions))
    items = db.scalars(select(Application).where(*conditions).order_by(Application.created_at.desc(), Application.id.desc()).limit(limit).offset(offset)).all()
    return {'items': items, 'total': total}


@app.get(ROOT + '/{id}', response_model=ApplicationOut)
def read(id: UUID, db: DB):
    return get_item(db, id)


@app.get(ROOT + '/{id}/actions', response_model=ActionsOut)
def actions(id: UUID, db: DB, role: Role):
    item = get_item(db, id)
    return {'actions': STATES[item.status]().available(role)}


@app.post(ROOT + '/{id}/actions/{action}', response_model=ApplicationOut)
def execute(id: UUID, action: str, data: ActionInput, db: DB, role: Role, actor: Actor):
    with db.begin():
        item = get_item(db, id, lock=True)
        old = item.status
        STATES[old]().execute(item, action, role, data)
        item.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
        record(db, item, action, old, role, actor, data.comment)
    return item


@app.get(ROOT + '/{id}/history', response_model=list[HistoryOut])
def history(id: UUID, db: DB):
    get_item(db, id)
    return db.scalars(select(History).where(History.application_id == id).order_by(History.id)).all()


@app.get('/health', response_model=HealthOut)
def health(db: DB):
    try:
        db.execute(text('SELECT 1'))
    except SQLAlchemyError:
        raise DomainError(503, 'database_unavailable', 'База данных недоступна') from None
    return {'status': 'ok', 'db': 'ok'}
