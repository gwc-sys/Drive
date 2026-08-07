import uuid
from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from ..models import AuditLog, Course, User, Vehicle
from ..repositories.catalog import CatalogRepository
from ..schemas import CourseCreate, CourseUpdate, VehicleCreate, VehicleUpdate


class CatalogService:
    def __init__(self, db: AsyncSession):
        self.db, self.repo = db, CatalogRepository(db)

    def audit(self, user: User, action: str, entity: str, entity_id: uuid.UUID, details: str | None = None):
        self.db.add(AuditLog(branch_id=user.branch_id, user_id=user.id, action=action, entity=entity, entity_id=entity_id, details=details))

    async def list_courses(self, user: User, search, active, page, size):
        return await self.repo.list_courses(user.branch_id, search, active, (page - 1) * size, size)

    async def get_course(self, user: User, entity_id: uuid.UUID):
        entity = await self.repo.get_course(user.branch_id, entity_id)
        if not entity:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Course not found")
        return entity

    async def create_course(self, user: User, body: CourseCreate):
        if await self.repo.course_name_exists(user.branch_id, body.name):
            raise HTTPException(status.HTTP_409_CONFLICT, "Course name already exists in this branch")
        entity = Course(branch_id=user.branch_id, **body.model_dump())
        self.db.add(entity); await self.db.flush(); self.audit(user, "course.created", "course", entity.id)
        await self._commit(); await self.db.refresh(entity); return entity

    async def update_course(self, user: User, entity_id: uuid.UUID, body: CourseUpdate):
        entity = await self.get_course(user, entity_id); changes = body.model_dump(exclude_unset=True)
        if "name" in changes and await self.repo.course_name_exists(user.branch_id, changes["name"], entity_id):
            raise HTTPException(status.HTTP_409_CONFLICT, "Course name already exists in this branch")
        for key, value in changes.items(): setattr(entity, key, value)
        self.audit(user, "course.updated", "course", entity.id, ",".join(changes)); await self._commit(); await self.db.refresh(entity); return entity

    async def list_vehicles(self, user: User, search, active, page, size):
        return await self.repo.list_vehicles(user.branch_id, search, active, (page - 1) * size, size)

    async def get_vehicle(self, user: User, entity_id: uuid.UUID):
        entity = await self.repo.get_vehicle(user.branch_id, entity_id)
        if not entity: raise HTTPException(status.HTTP_404_NOT_FOUND, "Vehicle not found")
        return entity

    async def create_vehicle(self, user: User, body: VehicleCreate):
        number = body.vehicle_number.upper().strip()
        if await self.repo.vehicle_number_exists(user.branch_id, number): raise HTTPException(status.HTTP_409_CONFLICT, "Vehicle number already exists in this branch")
        entity = Vehicle(branch_id=user.branch_id, **(body.model_dump() | {"vehicle_number": number}))
        self.db.add(entity); await self.db.flush(); self.audit(user, "vehicle.created", "vehicle", entity.id)
        await self._commit(); await self.db.refresh(entity); return entity

    async def update_vehicle(self, user: User, entity_id: uuid.UUID, body: VehicleUpdate):
        entity = await self.get_vehicle(user, entity_id); changes = body.model_dump(exclude_unset=True)
        if "vehicle_number" in changes:
            changes["vehicle_number"] = changes["vehicle_number"].upper().strip()
            if await self.repo.vehicle_number_exists(user.branch_id, changes["vehicle_number"], entity_id): raise HTTPException(status.HTTP_409_CONFLICT, "Vehicle number already exists in this branch")
        for key, value in changes.items(): setattr(entity, key, value)
        self.audit(user, "vehicle.updated", "vehicle", entity.id, ",".join(changes)); await self._commit(); await self.db.refresh(entity); return entity

    async def _commit(self):
        try: await self.db.commit()
        except IntegrityError:
            await self.db.rollback(); raise HTTPException(status.HTTP_409_CONFLICT, "Record conflicts with existing data")

