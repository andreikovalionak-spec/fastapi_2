from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .database import AsyncSessionLocal, Base, engine
from .models import Advertisement
from .schemas import AdvertisementCreate, AdvertisementOut, AdvertisementUpdate


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


app = FastAPI(title="Ads Service", lifespan=lifespan)


async def get_db() -> AsyncSession:
    async with AsyncSessionLocal() as db:
        yield db


@app.post("/advertisement", response_model=AdvertisementOut, status_code=201)
async def create_ad(data: AdvertisementCreate, db: AsyncSession = Depends(get_db)):
    ad = Advertisement(**data.model_dump())
    db.add(ad)
    await db.commit()
    await db.refresh(ad)
    return ad


@app.get("/advertisement", response_model=list[AdvertisementOut])
async def search_ads(
    title: str | None = Query(None),
    author: str | None = Query(None),
    price_min: float | None = Query(None, ge=0),
    price_max: float | None = Query(None, ge=0),
    description: str | None = Query(None),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Advertisement)
    if title is not None:
        stmt = stmt.where(Advertisement.title.ilike(f"%{title}%"))
    if author is not None:
        stmt = stmt.where(Advertisement.author.ilike(f"%{author}%"))
    if description is not None:
        stmt = stmt.where(Advertisement.description.ilike(f"%{description}%"))
    if price_min is not None:
        stmt = stmt.where(Advertisement.price >= price_min)
    if price_max is not None:
        stmt = stmt.where(Advertisement.price <= price_max)
    result = await db.scalars(stmt)
    return list(result)


@app.get("/advertisement/{ad_id}", response_model=AdvertisementOut)
async def get_ad(ad_id: int, db: AsyncSession = Depends(get_db)):
    ad = await db.get(Advertisement, ad_id)
    if ad is None:
        raise HTTPException(status_code=404, detail="Advertisement not found")
    return ad


@app.patch("/advertisement/{ad_id}", response_model=AdvertisementOut)
async def update_ad(ad_id: int, data: AdvertisementUpdate, db: AsyncSession = Depends(get_db)):
    ad = await db.get(Advertisement, ad_id)
    if ad is None:
        raise HTTPException(status_code=404, detail="Advertisement not found")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(ad, field, value)
    await db.commit()
    await db.refresh(ad)
    return ad


@app.delete("/advertisement/{ad_id}", status_code=204)
async def delete_ad(ad_id: int, db: AsyncSession = Depends(get_db)):
    ad = await db.get(Advertisement, ad_id)
    if ad is None:
        raise HTTPException(status_code=404, detail="Advertisement not found")
    await db.delete(ad)
    await db.commit()
    return Response(status_code=204)
