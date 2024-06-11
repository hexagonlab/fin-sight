from sqlalchemy.orm import Session

from . import models, schemas


def get_user_by_api_key(db: Session, api_key: str):
    return db.query(models.User).filter(models.User.api_key == api_key).first()


def write_access_log(db: Session, data: schemas.AccessLogCreate):
    db_log = models.AccessLog(**data.model_dump())
    db.add(db_log)
    db.commit()
    db.refresh(db_log)
    return db_log
