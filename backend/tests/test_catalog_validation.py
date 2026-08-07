from decimal import Decimal
import pytest
from pydantic import ValidationError
from app.schemas import CourseCreate, VehicleCreate

def test_valid_course():
    course = CourseCreate(name="Four Wheeler Training", vehicle_type="LMV", total_sessions=21, price=Decimal("7000.00"), duration_days=30)
    assert course.total_sessions == 21
    assert course.price == Decimal("7000.00")

@pytest.mark.parametrize("sessions,price", [(0, Decimal("100")), (10, Decimal("-1"))])
def test_course_rejects_invalid_business_values(sessions, price):
    with pytest.raises(ValidationError): CourseCreate(name="Invalid", vehicle_type="LMV", total_sessions=sessions, price=price, duration_days=30)

def test_vehicle_normalized_fields_are_validated():
    vehicle = VehicleCreate(name="Training Car", vehicle_number="MH 14 AB 1234", brand="Maruti", model="Swift", transmission="manual", vehicle_type="LMV")
    assert vehicle.transmission == "manual"

def test_vehicle_rejects_unknown_transmission():
    with pytest.raises(ValidationError): VehicleCreate(name="Training Car", vehicle_number="MH14AB1234", brand="Maruti", model="Swift", transmission="cvt-ish", vehicle_type="LMV")

