from fastapi import Depends, HTTPException

from api.auth.api_key import validate_user
from api.auth.jwt import JWTBearer


async def authorizor(
    key_result=Depends(validate_user), jwt_result=Depends(JWTBearer())
):
    if not (key_result or jwt_result):
        raise HTTPException(status_code=401, detail="Unauthorized")

    if key_result:
        return key_result
    return jwt_result
