import uuid
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from ..models import Student


class StudentRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def list(self, branch_id: uuid.UUID, search: str | None, active: bool | None, offset: int, limit: int):
        filters = [Student.branch_id == branch_id]
        if search:
            pattern = f"%{search.strip()}%"
            filters.append(or_(Student.full_name.ilike(pattern), Student.student_number.ilike(pattern), Student.mobile.ilike(pattern)))
        if active is not None:
            filters.append(Student.active == active)
        total = await self.db.scalar(select(func.count(Student.id)).where(*filters))
        items = (await self.db.scalars(select(Student).where(*filters).order_by(Student.created_at.desc()).offset(offset).limit(limit))).all()
        return list(items), int(total or 0)

    async def get(self, branch_id: uuid.UUID, student_id: uuid.UUID):
        return await self.db.scalar(select(Student).where(Student.id == student_id, Student.branch_id == branch_id))

    async def number_exists(self, branch_id: uuid.UUID, student_number: str):
        return bool(await self.db.scalar(select(Student.id).where(Student.branch_id == branch_id, Student.student_number == student_number)))

    def add(self, student: Student):
        self.db.add(student)

    async def delete(self, student: Student):
        await self.db.delete(student)

