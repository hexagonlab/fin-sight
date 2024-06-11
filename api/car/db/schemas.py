from datetime import datetime

from pydantic import BaseModel


class User(BaseModel):
    id: int
    name: str
    api_key: str
    is_enabled: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.strftime(r"%Y-%m-%d %H:%M"),
        }


class AccessLogBase(BaseModel):
    user_id: int
    ip_address: str
    meta_data: dict


class AccessLogCreate(AccessLogBase):
    pass


class AccessLog(AccessLogBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.strftime(r"%Y-%m-%d %H:%M"),
        }
