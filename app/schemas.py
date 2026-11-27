from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class AdvertisementCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = ""
    price: float = Field(gt=0)
    author: str = Field(min_length=1, max_length=100)


class AdvertisementUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    price: float | None = Field(default=None, gt=0)
    author: str | None = Field(default=None, min_length=1, max_length=100)


class AdvertisementOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    price: float
    author: str
    created_at: datetime
