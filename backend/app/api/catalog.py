import uuid
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from ..database import get_db
from ..models import Role, User
from ..schemas import CourseCreate, CourseOut, CoursePage, CourseUpdate, VehicleCreate, VehicleOut, VehiclePage, VehicleUpdate
from ..security import require_roles
from ..services.catalog import CatalogService

router = APIRouter(prefix="/api/v1", tags=["Courses and Vehicles"])
read_roles = require_roles(Role.super_admin, Role.owner, Role.receptionist, Role.instructor)
admin_roles = require_roles(Role.super_admin, Role.owner)

@router.get("/courses", response_model=CoursePage)
async def courses(search: str | None = None, active: bool | None = None, page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100), user: User = Depends(read_roles), db: AsyncSession = Depends(get_db)):
    items, total = await CatalogService(db).list_courses(user, search, active, page, page_size); return CoursePage(items=items, total=total, page=page, page_size=page_size)

@router.post("/courses", response_model=CourseOut, status_code=201)
async def create_course(body: CourseCreate, user: User = Depends(admin_roles), db: AsyncSession = Depends(get_db)): return await CatalogService(db).create_course(user, body)

@router.get("/courses/{entity_id}", response_model=CourseOut)
async def course(entity_id: uuid.UUID, user: User = Depends(read_roles), db: AsyncSession = Depends(get_db)): return await CatalogService(db).get_course(user, entity_id)

@router.put("/courses/{entity_id}", response_model=CourseOut)
async def update_course(entity_id: uuid.UUID, body: CourseUpdate, user: User = Depends(admin_roles), db: AsyncSession = Depends(get_db)): return await CatalogService(db).update_course(user, entity_id, body)

@router.get("/vehicles", response_model=VehiclePage)
async def vehicles(search: str | None = None, active: bool | None = None, page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100), user: User = Depends(read_roles), db: AsyncSession = Depends(get_db)):
    items, total = await CatalogService(db).list_vehicles(user, search, active, page, page_size); return VehiclePage(items=items, total=total, page=page, page_size=page_size)

@router.post("/vehicles", response_model=VehicleOut, status_code=201)
async def create_vehicle(body: VehicleCreate, user: User = Depends(admin_roles), db: AsyncSession = Depends(get_db)): return await CatalogService(db).create_vehicle(user, body)

@router.get("/vehicles/{entity_id}", response_model=VehicleOut)
async def vehicle(entity_id: uuid.UUID, user: User = Depends(read_roles), db: AsyncSession = Depends(get_db)): return await CatalogService(db).get_vehicle(user, entity_id)

@router.put("/vehicles/{entity_id}", response_model=VehicleOut)
async def update_vehicle(entity_id: uuid.UUID, body: VehicleUpdate, user: User = Depends(admin_roles), db: AsyncSession = Depends(get_db)): return await CatalogService(db).update_vehicle(user, entity_id, body)

