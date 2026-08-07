import uuid
from decimal import Decimal
from datetime import date, time
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from .models import AttendanceStatus, Role


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    email: EmailStr
    full_name: str
    role: Role


class StudentCreate(BaseModel):
    student_number: str = Field(min_length=2, max_length=40)
    full_name: str = Field(min_length=2, max_length=160)
    mobile: str = Field(pattern=r"^\+?[0-9]{10,15}$")
    email: EmailStr | None = None
    date_of_birth: date | None = None
    gender: str | None = Field(default=None, max_length=30)
    address: str | None = Field(default=None, max_length=1000)
    emergency_contact: str | None = Field(default=None, pattern=r"^\+?[0-9]{10,15}$")
    joining_date: date = Field(default_factory=date.today)
    profile_photo_url: str | None = Field(default=None, max_length=500)


class StudentUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=160)
    mobile: str | None = Field(default=None, pattern=r"^\+?[0-9]{10,15}$")
    email: EmailStr | None = None
    date_of_birth: date | None = None
    gender: str | None = Field(default=None, max_length=30)
    address: str | None = Field(default=None, max_length=1000)
    emergency_contact: str | None = Field(default=None, pattern=r"^\+?[0-9]{10,15}$")
    joining_date: date | None = None
    profile_photo_url: str | None = Field(default=None, max_length=500)
    active: bool | None = None


class StudentOut(StudentCreate):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    active: bool


class StudentPage(BaseModel):
    items: list[StudentOut]
    total: int
    page: int
    page_size: int


class CourseCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    description: str | None = Field(default=None, max_length=3000)
    vehicle_type: str = Field(min_length=2, max_length=50)
    total_sessions: int = Field(gt=0, le=500)
    price: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    duration_days: int = Field(gt=0, le=3650)


class CourseUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=160)
    description: str | None = Field(default=None, max_length=3000)
    vehicle_type: str | None = Field(default=None, min_length=2, max_length=50)
    total_sessions: int | None = Field(default=None, gt=0, le=500)
    price: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    duration_days: int | None = Field(default=None, gt=0, le=3650)
    active: bool | None = None


class CourseOut(CourseCreate):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    active: bool


class CoursePage(BaseModel):
    items: list[CourseOut]
    total: int
    page: int
    page_size: int


class VehicleCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    vehicle_number: str = Field(min_length=4, max_length=30, pattern=r"^[A-Za-z0-9 -]+$")
    brand: str = Field(min_length=1, max_length=80)
    model: str = Field(min_length=1, max_length=80)
    transmission: str = Field(pattern=r"^(manual|automatic)$")
    vehicle_type: str = Field(min_length=2, max_length=50)
    registration_expiry: date | None = None
    insurance_expiry: date | None = None
    puc_expiry: date | None = None


class VehicleUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=160)
    vehicle_number: str | None = Field(default=None, min_length=4, max_length=30, pattern=r"^[A-Za-z0-9 -]+$")
    brand: str | None = Field(default=None, min_length=1, max_length=80)
    model: str | None = Field(default=None, min_length=1, max_length=80)
    transmission: str | None = Field(default=None, pattern=r"^(manual|automatic)$")
    vehicle_type: str | None = Field(default=None, min_length=2, max_length=50)
    registration_expiry: date | None = None
    insurance_expiry: date | None = None
    puc_expiry: date | None = None
    active: bool | None = None


class VehicleOut(VehicleCreate):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    active: bool


class VehiclePage(BaseModel):
    items: list[VehicleOut]
    total: int
    page: int
    page_size: int


class SubscriptionCreate(BaseModel):
    student_id: uuid.UUID
    course_id: uuid.UUID
    vehicle_id: uuid.UUID | None = None
    plan_name: str = Field(min_length=2, max_length=160)
    total_sessions: int = Field(gt=0, le=500)
    completed_sessions: int = Field(default=0, ge=0)
    price: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    start_date: date
    end_date: date | None = None
    status: str = Field(default="active", pattern=r"^(active|completed|expired|cancelled)$")

class SubscriptionUpdate(BaseModel):
    vehicle_id: uuid.UUID | None = None
    plan_name: str | None = Field(default=None, min_length=2, max_length=160)
    total_sessions: int | None = Field(default=None, gt=0, le=500)
    completed_sessions: int | None = Field(default=None, ge=0)
    price: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    end_date: date | None = None
    status: str | None = Field(default=None, pattern=r"^(active|completed|expired|cancelled)$")

class SubscriptionOut(SubscriptionCreate):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID

class ClassCreate(BaseModel):
    student_id: uuid.UUID
    instructor_id: uuid.UUID | None = None
    vehicle_id: uuid.UUID
    course_id: uuid.UUID
    subscription_id: uuid.UUID
    scheduled_date: date
    start_time: time
    end_time: time
    status: str = Field(default="scheduled", pattern=r"^(scheduled|completed|cancelled|missed)$")

class ClassUpdate(BaseModel):
    instructor_id: uuid.UUID | None = None
    vehicle_id: uuid.UUID | None = None
    scheduled_date: date | None = None
    start_time: time | None = None
    end_time: time | None = None
    status: str | None = Field(default=None, pattern=r"^(scheduled|completed|cancelled|missed)$")

class ClassOut(ClassCreate):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID

class TodayClass(BaseModel):
    id: uuid.UUID
    student_id: uuid.UUID
    student_name: str
    initials: str
    vehicle_id: uuid.UUID
    vehicle_name: str
    course_name: str
    time: time
    completed_sessions: int
    total_sessions: int
    attendance_status: AttendanceStatus | None
    attendance_id: uuid.UUID | None

class DashboardSummary(BaseModel):
    active_students: int
    present_today: int
    scheduled_students: int
    total_classes_today: int
    active_plan_value: Decimal
    next_class_time: time | None


class AttendanceCreate(BaseModel):
    student_id: uuid.UUID
    class_schedule_id: uuid.UUID
    instructor_id: uuid.UUID | None = None
    attendance_date: date
    check_in: time | None = None
    check_out: time | None = None
    status: AttendanceStatus
    remarks: str | None = Field(default=None, max_length=500)


class AttendanceUpdate(BaseModel):
    check_in: time | None = None
    check_out: time | None = None
    status: AttendanceStatus | None = None
    remarks: str | None = Field(default=None, max_length=500)


class AttendanceOut(AttendanceCreate):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    locked: bool
