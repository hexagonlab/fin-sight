from fastapi import Depends, Request, Security
from fastapi.security import APIKeyHeader
from sqlalchemy.orm import Session

from api.db.crud import get_user_by_api_key
from api.db.database import SessionLocal
from api.db.models import User

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def validate_user(
    request: Request,
    db: Session = Depends(get_db),
    api_key_header: str = Security(api_key_header),
):
    user: User | None = get_user_by_api_key(db, api_key_header)
    if user:
        if not user.is_enabled:
            return None
        request.state.user = {"uuid": user.id}
        return user
    return None
