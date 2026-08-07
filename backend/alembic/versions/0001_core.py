"""Core branch, user, student and attendance schema."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0001_core"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    role = postgresql.ENUM("super_admin", "owner", "receptionist", "instructor", "student", name="user_role", create_type=False)
    attendance_status = postgresql.ENUM("present", "absent", "late", "leave", name="attendance_status", create_type=False)
    role.create(op.get_bind(), checkfirst=True)
    attendance_status.create(op.get_bind(), checkfirst=True)
    op.create_table("branches", sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True), sa.Column("name", sa.String(160), nullable=False), sa.Column("code", sa.String(30), nullable=False, unique=True), sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()), sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()), sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()))
    op.create_index("ix_branches_code", "branches", ["code"], unique=True)
    op.create_table("users", sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True), sa.Column("branch_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("branches.id", ondelete="RESTRICT"), nullable=False), sa.Column("email", sa.String(254), nullable=False, unique=True), sa.Column("full_name", sa.String(160), nullable=False), sa.Column("password_hash", sa.String(255), nullable=False), sa.Column("role", role, nullable=False), sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()), sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()), sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()))
    op.create_index("ix_users_branch_id", "users", ["branch_id"])
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_table("students", sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True), sa.Column("branch_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("branches.id", ondelete="RESTRICT"), nullable=False), sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), unique=True), sa.Column("student_number", sa.String(40), nullable=False), sa.Column("full_name", sa.String(160), nullable=False), sa.Column("mobile", sa.String(20), nullable=False), sa.Column("email", sa.String(254)), sa.Column("joining_date", sa.Date(), nullable=False), sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()), sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()), sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()), sa.UniqueConstraint("branch_id", "student_number", name="uq_branch_student_number"))
    op.create_index("ix_students_branch_id", "students", ["branch_id"])
    op.create_table("attendance", sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True), sa.Column("branch_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("branches.id", ondelete="RESTRICT"), nullable=False), sa.Column("student_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("students.id", ondelete="CASCADE"), nullable=False), sa.Column("instructor_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL")), sa.Column("attendance_date", sa.Date(), nullable=False), sa.Column("check_in", sa.Time()), sa.Column("check_out", sa.Time()), sa.Column("status", attendance_status, nullable=False), sa.Column("remarks", sa.String(500)), sa.Column("marked_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False), sa.Column("locked", sa.Boolean(), nullable=False, server_default=sa.false()), sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()), sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()), sa.UniqueConstraint("student_id", "attendance_date", name="uq_student_attendance_date"))
    op.create_index("ix_attendance_branch_date", "attendance", ["branch_id", "attendance_date"])
    op.create_table("refresh_tokens", sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True), sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False), sa.Column("token_hash", sa.String(64), nullable=False, unique=True), sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False), sa.Column("revoked", sa.Boolean(), nullable=False, server_default=sa.false()))


def downgrade():
    for table in ("refresh_tokens", "attendance", "students", "users", "branches"):
        op.drop_table(table)
    postgresql.ENUM(name="attendance_status").drop(op.get_bind(), checkfirst=True)
    postgresql.ENUM(name="user_role").drop(op.get_bind(), checkfirst=True)

