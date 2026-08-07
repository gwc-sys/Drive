import uuid
from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession
from ..database import get_db
from ..models import Role, User
from ..schemas import StudentCreate, StudentOut, StudentPage, StudentUpdate
from ..security import require_roles
from ..services.students import StudentService


router = APIRouter(prefix="/api/v1/students", tags=["Students"])
read_roles = require_roles(Role.super_admin, Role.owner, Role.receptionist, Role.instructor)
write_roles = require_roles(Role.super_admin, Role.owner, Role.receptionist)


@router.get("", response_model=StudentPage)
async def list_students(search: str | None = None, active: bool | None = None, page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100), user: User = Depends(read_roles), db: AsyncSession = Depends(get_db)):
    items, total = await StudentService(db).list(user, search, active, page, page_size)
    return StudentPage(items=items, total=total, page=page, page_size=page_size)


@router.post("", response_model=StudentOut, status_code=status.HTTP_201_CREATED)
async def create_student(body: StudentCreate, user: User = Depends(write_roles), db: AsyncSession = Depends(get_db)):
    return await StudentService(db).create(user, body)


@router.get("/{student_id}", response_model=StudentOut)
async def get_student(student_id: uuid.UUID, user: User = Depends(read_roles), db: AsyncSession = Depends(get_db)):
    return await StudentService(db).get(user, student_id)


@router.put("/{student_id}", response_model=StudentOut)
async def update_student(student_id: uuid.UUID, body: StudentUpdate, user: User = Depends(write_roles), db: AsyncSession = Depends(get_db)):
    return await StudentService(db).update(user, student_id, body)


@router.delete("/{student_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_student(student_id: uuid.UUID, user: User = Depends(require_roles(Role.super_admin, Role.owner)), db: AsyncSession = Depends(get_db)):
    await StudentService(db).delete(user, student_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

