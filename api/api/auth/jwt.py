import json
import time
from typing import Dict
from urllib import error as url_error
from urllib import request as url_request
from urllib.parse import unquote

import jwt
from decouple import config
from fastapi import HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

JWT_SECRET = config("JWT_SECRET")
JWT_ALGORITHM = "HS256"


class JWTBearer(HTTPBearer):
    def __init__(self, auto_error: bool = False):
        super(JWTBearer, self).__init__(auto_error=auto_error)

    user = None

    async def __call__(self, request: Request):
        credentials: HTTPAuthorizationCredentials = await super(
            JWTBearer, self
        ).__call__(request)

        if not credentials:
            return None

        if not credentials.scheme == "Bearer":
            raise HTTPException(
                status_code=403, detail="Invalid authentication scheme."
            )
        if not self.verify_jwt(credentials.credentials):
            raise HTTPException(
                status_code=403, detail="Invalid token or expired token."
            )
        if not self.user:
            raise HTTPException(status_code=403, detail="Invalid token")
        request.state.user = self.user
        return credentials.credentials

    def verify_jwt(self, jwtoken: str) -> bool:
        if not jwtoken:
            return False

        isTokenValid: bool = False
        access_token = ""
        try:
            unquoted = unquote(jwtoken)
            token_obj = json.loads(unquoted)
            access_token = token_obj["access_token"]
        except Exception:
            access_token = jwtoken

        try:
            payload = self.decodeJWT(access_token)
            if payload and payload.get("sub"):
                self.user = {"uuid": payload["sub"]}
            else:
                self.user = None
        except Exception:
            payload = None
            self.user = None

        # Supabase hosted projects may use signing keys that can't be validated
        # with a local symmetric secret. In that case, validate the token against
        # Supabase Auth directly using the project secret key.
        if not payload:
            payload = self.verify_with_supabase(access_token)
            if payload and payload.get("sub"):
                self.user = {"uuid": payload["sub"]}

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

    def verify_with_supabase(self, token: str) -> Dict:
        try:
            unverified = jwt.decode(
                token,
                options={"verify_signature": False, "verify_aud": False},
                algorithms=["HS256", "RS256"],
            )

            iss = unverified.get("iss")
            if not iss or not JWT_SECRET.startswith("sb_secret_"):
                return {}

            user_endpoint = f"{iss.rstrip('/')}/user"
            req = url_request.Request(
                user_endpoint,
                method="GET",
                headers={
                    "Authorization": f"Bearer {token}",
                    "apikey": JWT_SECRET,
                },
            )

            with url_request.urlopen(req, timeout=5) as response:
                if response.status != 200:
                    return {}

                data = json.loads(response.read().decode("utf-8"))
                user_id = data.get("id")
                if not user_id:
                    return {}

                return {"sub": user_id, "exp": int(time.time()) + 60}
        except (url_error.URLError, TimeoutError, ValueError, KeyError):
            return {}
        except Exception:
            return {}
