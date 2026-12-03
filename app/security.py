import datetime
import uuid

import jwt
from passlib.context import CryptContext

from .config import JWT_ALGORITHM, SECRET_KEY, TOKEN_TTL


pwd_context = CryptContext(schemes=["pbkdf2_sha256"])


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return pwd_context.verify(password, password_hash)


def create_access_token(user_id: int, group: str) -> str:
    payload = {
        "sub": str(user_id),
        "group": group,
        "exp": datetime.datetime.now(datetime.timezone.utc) + TOKEN_TTL,
        "jti": uuid.uuid4().hex,
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=JWT_ALGORITHM)


def decode_access_token(token: str) -> dict:
    return jwt.decode(token, SECRET_KEY, algorithms=[JWT_ALGORITHM])
