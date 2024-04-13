import json
from urllib.parse import unquote
from fastapi import HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from ..supabase.client import supabase

class JWTBearer(HTTPBearer):
    def __init__(self, auto_error: bool = True):
        super(JWTBearer, self).__init__(auto_error=auto_error)

    async def __call__(self, request: Request):
        credentials: HTTPAuthorizationCredentials = await super(JWTBearer, self).__call__(request)
        if credentials:
            if not credentials.scheme == "Bearer":
                raise HTTPException(status_code=401, detail="Invalid authentication scheme.")
            if not self.verify_jwt(credentials.credentials, request):
                raise HTTPException(status_code=401, detail="Invalid credentials.")
            return credentials.credentials
        else:
            raise HTTPException(status_code=401, detail="Invalid credentials.")

    def verify_jwt(self, jwtoken: str, request: Request) -> bool:
        try:
            unquoted = unquote(jwtoken)
            jwt = json.loads(unquoted)
            
            access_token = jwt['access_token']
            refresh_token = jwt['refresh_token']

            user = supabase.auth.set_session(access_token, refresh_token)

            request.state.user = user
            return True
        except JWTError:
            return False
        except ValueError:
            return False