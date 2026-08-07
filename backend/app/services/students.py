import uuid
from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from ..models import AuditLog, Student, User
from ..repositories.students import StudentRepository
from ..schemas import StudentCreate, StudentUpdate


class StudentService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = StudentRepository(db)

    async def list(self, user: User, search: str | None, active: bool | None, page: int, page_size: int):
        return await self.repo.list(user.branch_id, search, active, (page - 1) * page_size, page_size)

    async def get(self, user: User, student_id: uuid.UUID) -> Student:
        student = await self.repo.get(user.branch_id, student_id)
        if not student:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Student not found")
        return student

    async def create(self, user: User, body: StudentCreate) -> Student:
        if await self.repo.number_exists(user.branch_id, body.student_number):
            raise HTTPException(status.HTTP_409_CONFLICT, "Student ID already exists in this branch")
        student = Student(branch_id=user.branch_id, **body.model_dump())
        self.repo.add(student)
        await self.db.flush()
        self.db.add(AuditLog(branch_id=user.branch_id, user_id=user.id, action="student.created", entity="student", entity_id=student.id))
        try:
            await self.db.commit()
        except IntegrityError:
            await self.db.rollback()
            raise HTTPException(status.HTTP_409_CONFLICT, "Student conflicts with an existing record")
        await self.db.refresh(student)
        return student

    async def update(self, user: User, student_id: uuid.UUID, body: StudentUpdate) -> Student:
        student = await self.get(user, student_id)
        changes = body.model_dump(exclude_unset=True)
        for key, value in changes.items():
            setattr(student, key, value)
        self.db.add(AuditLog(branch_id=user.branch_id, user_id=user.id, action="student.updated", entity="student", entity_id=student.id, details=",".join(changes.keys())))
        await self.db.commit()
        await self.db.refresh(student)
        return student

    async def delete(self, user: User, student_id: uuid.UUID):
        student = await self.get(user, student_id)
        self.db.add(AuditLog(branch_id=user.branch_id, user_id=user.id, action="student.deleted", entity="student", entity_id=student.id))
        await self.repo.delete(student)
        await self.db.commit()

