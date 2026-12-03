from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Query, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .database import Base, engine
from .deps import get_current_user, get_current_user_optional, get_db
from .models import Advertisement, Group, User
from .schemas import (
    AdvertisementCreate,
    AdvertisementOut,
    AdvertisementPatch,
    LoginRequest,
    TokenOut,
    UserCreate,
    UserOut,
    UserPatch,
)
from .security import create_access_token, hash_password, verify_password


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


app = FastAPI(title="Ads Service", lifespan=lifespan)


@app.post("/login", response_model=TokenOut)
async def login(data: LoginRequest, db: AsyncSession = Depends(get_db)):
    user = await db.scalar(select(User).where(User.name == data.name))
    if user is None or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect name or password")
    return TokenOut(access_token=create_access_token(user.id, user.group.value))



@app.get("/user", response_model=list[UserOut])
async def list_users(
    _: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return list(await db.scalars(select(User)))


@app.get("/user/{user_id}", response_model=UserOut)
async def get_user(user_id: int, db: AsyncSession = Depends(get_db)):
    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@app.post("/user", response_model=UserOut, status_code=201)
async def create_user(data: UserCreate, db: AsyncSession = Depends(get_db)):
    if await db.scalar(select(User).where(User.name == data.name)):
        raise HTTPException(status_code=409, detail="Name already taken")
    user = User(
        name=data.name,
        email=data.email,
        password_hash=hash_password(data.password),
        group=data.group,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


@app.patch("/user/{user_id}", response_model=UserOut)
async def patch_user(
    user_id: int,
    data: UserPatch,
    current: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    if current.id != user.id and current.group != Group.admin:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    for field, value in data.model_dump(exclude_unset=True).items():
        if field == "password":
            setattr(user, "password_hash", hash_password(value))
        else:
            setattr(user, field, value)
    await db.commit()
    await db.refresh(user)
    return user


@app.delete("/user/{user_id}", status_code=204)
async def delete_user(
    user_id: int,
    current: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    if current.id != user.id and current.group != Group.admin:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    await db.delete(user)
    await db.commit()
    return Response(status_code=204)


@app.post("/advertisement", response_model=AdvertisementOut, status_code=201)
async def create_ad(
    data: AdvertisementCreate,
    current: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    ad = Advertisement(**data.model_dump(), user_id=current.id)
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
    return list(await db.scalars(stmt))


@app.get("/advertisement/{ad_id}", response_model=AdvertisementOut)
async def get_ad(ad_id: int, db: AsyncSession = Depends(get_db)):
    ad = await db.get(Advertisement, ad_id)
    if ad is None:
        raise HTTPException(status_code=404, detail="Advertisement not found")
    return ad


@app.patch("/advertisement/{ad_id}", response_model=AdvertisementOut)
async def patch_ad(
    ad_id: int,
    data: AdvertisementPatch,
    current: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    ad = await db.get(Advertisement, ad_id)
    if ad is None:
        raise HTTPException(status_code=404, detail="Advertisement not found")
    if ad.user_id != current.id and current.group != Group.admin:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(ad, field, value)
    await db.commit()
    await db.refresh(ad)
    return ad


@app.delete("/advertisement/{ad_id}", status_code=204)
async def delete_ad(
    ad_id: int,
    current: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    ad = await db.get(Advertisement, ad_id)
    if ad is None:
        raise HTTPException(status_code=404, detail="Advertisement not found")
    if ad.user_id != current.id and current.group != Group.admin:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    await db.delete(ad)
    await db.commit()
    return Response(status_code=204)
