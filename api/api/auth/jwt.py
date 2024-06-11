import json
import time
from typing import Dict
from urllib.parse import unquote

import jwt
from decouple import config
from fastapi import HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

JWT_SECRET = config("JWT_SECRET")
JWT_ALGORITHM = "HS256"


class JWTBearer(HTTPBearer):
    def __init__(self, auto_error: bool = True):
        super(JWTBearer, self).__init__(auto_error=auto_error)

    user = None

    async def __call__(self, request: Request):
        credentials: HTTPAuthorizationCredentials = await super(
            JWTBearer, self
        ).__call__(request)
        if credentials:
            if not credentials.scheme == "Bearer":
                raise HTTPException(
                    status_code=403, detail="Invalid authentication scheme."
                )
            if not self.verify_jwt(credentials.credentials):
                raise HTTPException(
                    status_code=403, detail="Invalid token or expired token."
                )
            # user = self.get_user_from_JWT(credentials.credentials)
            if not self.user:
                raise HTTPException(status_code=403, detail="Invalid token")
            request.state.user = self.user
            return credentials.credentials
        else:
            raise HTTPException(status_code=403, detail="Invalid authorization code.")

    def verify_jwt(self, jwtoken: str) -> bool:
        isTokenValid: bool = False
        unquoted = unquote(jwtoken)
        jwt = json.loads(unquoted)

        access_token = jwt["access_token"]

        try:
            payload = self.decodeJWT(access_token)
            self.user = payload["user_metadata"]
            self.user["uuid"] = payload["user_metadata"]["sub"]
        except Exception:
            payload = None
        if payload:
            isTokenValid = True
        return isTokenValid

    def decodeJWT(self, token: str) -> Dict:
        try:
            decoded_token = jwt.decode(
                token,
                JWT_SECRET,
                algorithms=[JWT_ALGORITHM],
                options={"verify_aud": False},
            )
            return decoded_token if decoded_token["exp"] >= time.time() else None
        except Exception:
            return {}
