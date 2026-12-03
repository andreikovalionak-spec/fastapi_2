import uuid

from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr, Field

from .models import Group



class UserCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr | None = None
    password: str = Field(min_length=6)
    group: Group = Group.user

class UserPatch(BaseModel):
    name: str | None = Field(None, min_length=2, max_length=100)
    email: EmailStr | None = None
    password: str | None = Field(None, min_length=6)
    group: Group | None = None
class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str | None
    group: Group
    created_at: datetime


class LoginRequest(BaseModel):
    name: str
    password: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class AdvertisementCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1, max_length=1000)
    price: float = Field(ge=0)
    author: str = Field(min_length=1, max_length=100)

class AdvertisementPatch(BaseModel):
    title: str | None = Field(None, min_length=1, max_length=200)
    description: str | None = Field(None, min_length=1, max_length=1000)
    price: float | None = Field(None, ge=0)
    author: str | None = Field(None, min_length=1, max_length=100)



class AdvertisementOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    price: float
    author: str
    created_at: datetime
    user_id: int | None


