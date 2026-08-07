from datetime import date, datetime, timedelta, timezone
import uuid
from fastapi import Depends, FastAPI, HTTPException, Query, Request, status
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from .config import get_settings
from .database import get_db
from .models import Attendance, AttendanceStatus, AuditLog, ClassSchedule, RefreshToken, Role, Student, User
from .schemas import AttendanceCreate, AttendanceOut, AttendanceUpdate, LoginRequest, RefreshRequest, TokenPair, UserOut
from .security import create_token, current_user, decode_refresh_token, require_roles, token_digest, verify_password
from .api.students import router as students_router
from .api.catalog import router as catalog_router
from .api.operations import router as operations_router


settings = get_settings()
limiter = Limiter(key_func=get_remote_address)
app = FastAPI(title=settings.app_name, version="1.0.0", docs_url="/api/docs", openapi_url="/api/openapi.json")
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(CORSMiddleware, allow_origins=settings.origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
app.include_router(students_router)
app.include_router(catalog_router)
app.include_router(operations_router)


@app.get("/health")
async def health():
    return {"status": "healthy", "service": settings.app_name}


@app.post("/api/v1/auth/login", response_model=TokenPair)
@limiter.limit("5/minute")
async def login(request: Request, body: LoginRequest, db: AsyncSession = Depends(get_db)):
    user = await db.scalar(select(User).where(User.email == body.email.lower()))
    if not user or not verify_password(body.password, user.password_hash) or not user.active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid credentials")
    access = create_token(user, "access", timedelta(minutes=settings.access_token_minutes))
    refresh = create_token(user, "refresh", timedelta(days=settings.refresh_token_days))
    db.add(RefreshToken(user_id=user.id, token_hash=token_digest(refresh), expires_at=datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_days)))
    await db.commit()
    return TokenPair(access_token=access, refresh_token=refresh)


@app.post("/api/v1/auth/refresh", response_model=TokenPair)
async def refresh_tokens(body: RefreshRequest, db: AsyncSession = Depends(get_db)):
    payload = decode_refresh_token(body.refresh_token)
    stored = await db.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_digest(body.refresh_token), RefreshToken.revoked.is_(False)))
    if not stored or stored.expires_at <= datetime.now(timezone.utc):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Refresh session is no longer valid")
    user = await db.get(User, uuid.UUID(payload["sub"]))
    if not user or not user.active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Inactive user")
    stored.revoked = True
    access = create_token(user, "access", timedelta(minutes=settings.access_token_minutes))
    refresh = create_token(user, "refresh", timedelta(days=settings.refresh_token_days))
    db.add(RefreshToken(user_id=user.id, token_hash=token_digest(refresh), expires_at=datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_days)))
    await db.commit()
    return TokenPair(access_token=access, refresh_token=refresh)


@app.post("/api/v1/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(body: RefreshRequest, db: AsyncSession = Depends(get_db)):
    stored = await db.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_digest(body.refresh_token)))
    if stored:
        stored.revoked = True
        await db.commit()
    return None


@app.get("/api/v1/auth/me", response_model=UserOut)
async def me(user: User = Depends(current_user)):
    return user


attendance_roles = require_roles(Role.super_admin, Role.owner, Role.receptionist, Role.instructor)


@app.get("/api/v1/attendance", response_model=list[AttendanceOut])
async def list_attendance(
    attendance_date: date | None = None,
    student_id: uuid.UUID | None = None,
    attendance_status: AttendanceStatus | None = Query(None, alias="status"),
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    user: User = Depends(attendance_roles),
    db: AsyncSession = Depends(get_db),
):
    query = select(Attendance).where(Attendance.branch_id == user.branch_id)
    if attendance_date:
        query = query.where(Attendance.attendance_date == attendance_date)
    if student_id:
        query = query.where(Attendance.student_id == student_id)
    if attendance_status:
        query = query.where(Attendance.status == attendance_status)
    return list((await db.scalars(query.order_by(Attendance.attendance_date.desc()).offset(offset).limit(limit))).all())


@app.post("/api/v1/attendance", response_model=AttendanceOut, status_code=status.HTTP_201_CREATED)
async def mark_attendance(body: AttendanceCreate, user: User = Depends(attendance_roles), db: AsyncSession = Depends(get_db)):
    student = await db.scalar(select(Student).where(Student.id == body.student_id, Student.branch_id == user.branch_id))
    if not student:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Student not found")
    scheduled = await db.scalar(select(ClassSchedule).where(ClassSchedule.id == body.class_schedule_id, ClassSchedule.branch_id == user.branch_id))
    if not scheduled:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Scheduled class not found")
    if scheduled.student_id != student.id or scheduled.scheduled_date != body.attendance_date:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Student or date does not match scheduled class")
    record = Attendance(**body.model_dump(), branch_id=user.branch_id, marked_by=user.id)
    db.add(record)
    try:
        await db.flush()
        db.add(AuditLog(branch_id=user.branch_id, user_id=user.id, action="attendance.marked", entity="attendance", entity_id=record.id))
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Attendance is already marked for this student and date")
    await db.refresh(record)
    return record


@app.patch("/api/v1/attendance/{attendance_id}", response_model=AttendanceOut)
async def update_attendance(attendance_id: uuid.UUID, body: AttendanceUpdate, user: User = Depends(attendance_roles), db: AsyncSession = Depends(get_db)):
    record = await db.scalar(select(Attendance).where(Attendance.id == attendance_id, Attendance.branch_id == user.branch_id))
    if not record:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Attendance record not found")
    if record.locked:
        raise HTTPException(status.HTTP_423_LOCKED, "Locked attendance cannot be edited")
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(record, field, value)
    await db.commit()
    await db.refresh(record)
    return record


@app.post("/api/v1/attendance/{attendance_id}/lock", response_model=AttendanceOut)
async def lock_attendance(attendance_id: uuid.UUID, user: User = Depends(require_roles(Role.super_admin, Role.owner)), db: AsyncSession = Depends(get_db)):
    record = await db.scalar(select(Attendance).where(Attendance.id == attendance_id, Attendance.branch_id == user.branch_id))
    if not record:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Attendance record not found")
    record.locked = True
    await db.commit()
    await db.refresh(record)
    return record


@app.get("/api/v1/attendance/summary/{day}")
async def attendance_summary(day: date, user: User = Depends(attendance_roles), db: AsyncSession = Depends(get_db)):
    rows = await db.execute(select(Attendance.status, func.count(Attendance.id)).where(Attendance.branch_id == user.branch_id, Attendance.attendance_date == day).group_by(Attendance.status))
    counts = {item.value: count for item, count in rows.all()}
    return {"date": day, **{item.value: counts.get(item.value, 0) for item in AttendanceStatus}}
