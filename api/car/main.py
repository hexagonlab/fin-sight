import os
from contextlib import asynccontextmanager
from math import ceil
from typing import Annotated

import catboost
import pandas as pd
import redis.asyncio as redis
from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi_limiter import FastAPILimiter
from fastapi_limiter.depends import RateLimiter
from sqlalchemy.orm import Session

from car.auth import validate_user
from car.db import crud, models, schemas
from car.db.database import SessionLocal, engine
from car.validations.enums import HurdEnum
from car.validations.vehicle import VehicleInputData, VehicleOutputData

models.Base.metadata.create_all(bind=engine)

# get absolute path
DIRPATH = os.path.dirname(os.path.realpath(__file__))

model_path = os.path.join(DIRPATH, "model.json")
model = catboost.CatBoostRegressor()
model = model.load_model(model_path, format="json")

REDIS_URL = "redis://127.0.0.1:6379"


async def service_name_identifier(request: Request):
    ip_address = request.client.host
    return ip_address


async def custom_callback(_request: Request, _response: Response, pexpire: int):
    """
    default callback when too many requests
    :param request:
    :param pexpire: The remaining milliseconds
    :param response:
    :return:
    """
    expire = ceil(pexpire / 1000)

    raise HTTPException(
        status.HTTP_429_TOO_MANY_REQUESTS,
        f"Too Many Requests. Retry after {expire} seconds.",
        headers={"Retry-After": str(expire)},
    )


@asynccontextmanager
async def lifespan(_: FastAPI):
    redis_connection = redis.from_url(REDIS_URL, encoding="utf8")
    await FastAPILimiter.init(
        redis=redis_connection,
        identifier=service_name_identifier,
        http_callback=custom_callback,
    )
    yield
    await FastAPILimiter.close()


app = FastAPI(lifespan=lifespan, title="Finsight - Автомашины үнэлгээ", description="Хиймэл оюунд суурилсан автомашины үнэлгээний систем" )

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.get("/ping", dependencies=[Depends(RateLimiter(times=10, seconds=60))], tags=["check ping"], include_in_schema=False)
def read_root(user: Annotated[models.User, Depends(validate_user)]):

    return {"message": f"pong {user.name}"}


@app.post("/predict", response_model=VehicleOutputData, tags=["Үнэлгээ"])
async def predict(
    data: VehicleInputData,
    request: Request,
    user: Annotated[models.User, Depends(validate_user)],
    db: Session = Depends(get_db),
):
    if data.color in ["Хар", "Цагаан", "Сувдан цагаан", "Шаргал", "Саарал"]:
        data.color = "1"
    else:
        data.color = "0"

    if data.hurd == HurdEnum.right:
        data.hurd = "1"
    else:
        data.hurd = "0"

    meta_data = {
        "engine": [data.engine],
        "fwd_4wd": [data.fwd_4wd],
        "speed_box": [data.speed_box],
        "hurd": [data.hurd],
        "car": [f"{data.car} {data.mark}"],
        "motor": [str(data.motor)],
        "color": [data.color],
        "manufactured_year": [data.manufactured_year],
        "imported_year": [data.imported_year],
        "mileage": [data.mileage],
    }
    df = pd.DataFrame(meta_data)

    try:
        result = model.predict(df)

        client_host = request.client.host
        data = schemas.AccessLogCreate(
            user_id=user.id, ip_address=client_host, meta_data=meta_data
        )
        crud.write_access_log(db, data=data)
        return {"result": result}
    except Exception as e:
        print(e)
        return JSONResponse(status_code=500, content={"message": "Server error"})
