import uuid
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from ..models import Course, Vehicle


class CatalogRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def list_courses(self, branch_id: uuid.UUID, search: str | None, active: bool | None, offset: int, limit: int):
        filters = [Course.branch_id == branch_id]
        if search:
            pattern = f"%{search.strip()}%"
            filters.append(or_(Course.name.ilike(pattern), Course.vehicle_type.ilike(pattern)))
        if active is not None:
            filters.append(Course.active == active)
        total = await self.db.scalar(select(func.count(Course.id)).where(*filters))
        items = (await self.db.scalars(select(Course).where(*filters).order_by(Course.name).offset(offset).limit(limit))).all()
        return list(items), int(total or 0)

    async def list_vehicles(self, branch_id: uuid.UUID, search: str | None, active: bool | None, offset: int, limit: int):
        filters = [Vehicle.branch_id == branch_id]
        if search:
            pattern = f"%{search.strip()}%"
            filters.append(or_(Vehicle.name.ilike(pattern), Vehicle.vehicle_number.ilike(pattern), Vehicle.brand.ilike(pattern)))
        if active is not None:
            filters.append(Vehicle.active == active)
        total = await self.db.scalar(select(func.count(Vehicle.id)).where(*filters))
        items = (await self.db.scalars(select(Vehicle).where(*filters).order_by(Vehicle.name).offset(offset).limit(limit))).all()
        return list(items), int(total or 0)

    async def get_course(self, branch_id: uuid.UUID, entity_id: uuid.UUID):
        return await self.db.scalar(select(Course).where(Course.id == entity_id, Course.branch_id == branch_id))

    async def get_vehicle(self, branch_id: uuid.UUID, entity_id: uuid.UUID):
        return await self.db.scalar(select(Vehicle).where(Vehicle.id == entity_id, Vehicle.branch_id == branch_id))

    async def course_name_exists(self, branch_id: uuid.UUID, name: str, exclude_id: uuid.UUID | None = None):
        query = select(Course.id).where(Course.branch_id == branch_id, func.lower(Course.name) == name.strip().lower())
        if exclude_id:
            query = query.where(Course.id != exclude_id)
        return bool(await self.db.scalar(query))

    async def vehicle_number_exists(self, branch_id: uuid.UUID, number: str, exclude_id: uuid.UUID | None = None):
        query = select(Vehicle.id).where(Vehicle.branch_id == branch_id, func.lower(Vehicle.vehicle_number) == number.strip().lower())
        if exclude_id:
            query = query.where(Vehicle.id != exclude_id)
        return bool(await self.db.scalar(query))

