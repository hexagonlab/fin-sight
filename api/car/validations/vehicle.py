from typing import Annotated

from pydantic import BaseModel, Field

from car.validations.enums import (
    BrandEnum,
    ColorEnum,
    EngineEnum,
    FwdEnum,
    HurdEnum,
    MarkEnum,
    SpeedBoxEnum,
)


class VehicleInputData(BaseModel):
    engine: EngineEnum = EngineEnum.hybrid
    fwd_4wd: FwdEnum = FwdEnum.all
    speed_box: SpeedBoxEnum = SpeedBoxEnum.auto
    hurd: HurdEnum = HurdEnum.right
    car: BrandEnum = BrandEnum.Toyota
    mark: Annotated[MarkEnum, Field(exclude=True)] = MarkEnum.FourRunner
    motor: float = 4
    color: ColorEnum = ColorEnum.black
    manufactured_year: int = 2021
    imported_year: int = 2018
    mileage: int = 50000

    class Config:
        use_enum_values = True


class VehicleOutputData(BaseModel):
    result: float = 12000000
