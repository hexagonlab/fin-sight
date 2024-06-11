from fastapi import Depends, HTTPException, Security, status
from fastapi.security import APIKeyHeader
from sqlalchemy.orm import Session

from car.db.crud import get_user_by_api_key
from car.db.database import SessionLocal
from car.db.models import User

api_key_header = APIKeyHeader(name="X-API-Key")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def validate_user(
    db: Session = Depends(get_db), api_key_header: str = Security(api_key_header)
):
    user: User | None = get_user_by_api_key(db, api_key_header)
    if user:
        if not user.is_enabled:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="Идэвхигүй түлхүүр"
            )
        return user
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing or invalid API key"
    )
