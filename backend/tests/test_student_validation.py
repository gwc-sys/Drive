import pytest
from pydantic import ValidationError
from app.schemas import StudentCreate


def test_student_requires_valid_mobile():
    with pytest.raises(ValidationError):
        StudentCreate(student_number="KMS-1", full_name="Test Student", mobile="123")


def test_valid_student_payload():
    student = StudentCreate(student_number="KMS-1", full_name="Test Student", mobile="+919876543210")
    assert student.student_number == "KMS-1"
    assert student.joining_date is not None

