from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from .database import Base, engine, SessionLocal
from .models import Advertisement
from .schemas import AdvertisementCreate, AdvertisementUpdate, AdvertisementOut

app = FastAPI(title="Ads Service")


@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.post("/advertisement", response_model=AdvertisementOut, status_code=201)
def create_ad(data: AdvertisementCreate, db: Session = Depends(get_db)):
    ad = Advertisement(**data.model_dump())
    db.add(ad)
    db.commit()
    db.refresh(ad)
    return ad


@app.get("/advertisement", response_model=list[AdvertisementOut])
def search_ads(
    title: Optional[str] = Query(None),
    author: Optional[str] = Query(None),
    price_min: Optional[float] = Query(None, ge=0),
    price_max: Optional[float] = Query(None, ge=0),
    description: Optional[str] = Query(None),
    db: Session = Depends(get_db),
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
    return list(db.scalars(stmt))


@app.get("/advertisement/{ad_id}", response_model=AdvertisementOut)
def get_ad(ad_id: int, db: Session = Depends(get_db)):
    ad = db.get(Advertisement, ad_id)
    if ad is None:
        raise HTTPException(status_code=404, detail="Advertisement not found")
    return ad


@app.patch("/advertisement/{ad_id}", response_model=AdvertisementOut)
def update_ad(ad_id: int, data: AdvertisementUpdate, db: Session = Depends(get_db)):
    ad = db.get(Advertisement, ad_id)
    if ad is None:
        raise HTTPException(status_code=404, detail="Advertisement not found")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(ad, field, value)
    db.commit()
    db.refresh(ad)
    return ad


@app.delete("/advertisement/{ad_id}", status_code=204)
def delete_ad(ad_id: int, db: Session = Depends(get_db)):
    ad = db.get(Advertisement, ad_id)
    if ad is None:
        raise HTTPException(status_code=404, detail="Advertisement not found")
    db.delete(ad)
    db.commit()
    return JSONResponse(status_code=204, content=None)
