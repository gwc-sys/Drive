"""Courses and vehicles catalog."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0003_courses_vehicles"
down_revision = "0002_students_audit"
branch_labels = None
depends_on = None

timestamps = lambda: [sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False), sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False)]

def upgrade():
    op.create_table("courses", sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True), sa.Column("branch_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("branches.id", ondelete="RESTRICT"), nullable=False), sa.Column("name", sa.String(160), nullable=False), sa.Column("description", sa.Text()), sa.Column("vehicle_type", sa.String(50), nullable=False), sa.Column("total_sessions", sa.Integer(), nullable=False), sa.Column("price", sa.Numeric(12, 2), nullable=False), sa.Column("duration_days", sa.Integer(), nullable=False), sa.Column("active", sa.Boolean(), server_default=sa.true(), nullable=False), *timestamps(), sa.UniqueConstraint("branch_id", "name", name="uq_branch_course_name"), sa.CheckConstraint("total_sessions > 0", name="ck_course_sessions_positive"), sa.CheckConstraint("price >= 0", name="ck_course_price_nonnegative"), sa.CheckConstraint("duration_days > 0", name="ck_course_duration_positive"))
    op.create_index("ix_courses_branch_id", "courses", ["branch_id"]); op.create_index("ix_courses_name", "courses", ["name"]); op.create_index("ix_courses_vehicle_type", "courses", ["vehicle_type"]); op.create_index("ix_courses_active", "courses", ["active"])
    op.create_table("vehicles", sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True), sa.Column("branch_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("branches.id", ondelete="RESTRICT"), nullable=False), sa.Column("name", sa.String(160), nullable=False), sa.Column("vehicle_number", sa.String(30), nullable=False), sa.Column("brand", sa.String(80), nullable=False), sa.Column("model", sa.String(80), nullable=False), sa.Column("transmission", sa.String(30), nullable=False), sa.Column("vehicle_type", sa.String(50), nullable=False), sa.Column("registration_expiry", sa.Date()), sa.Column("insurance_expiry", sa.Date()), sa.Column("puc_expiry", sa.Date()), sa.Column("active", sa.Boolean(), server_default=sa.true(), nullable=False), *timestamps(), sa.UniqueConstraint("branch_id", "vehicle_number", name="uq_branch_vehicle_number"))
    op.create_index("ix_vehicles_branch_id", "vehicles", ["branch_id"]); op.create_index("ix_vehicles_name", "vehicles", ["name"]); op.create_index("ix_vehicles_vehicle_number", "vehicles", ["vehicle_number"]); op.create_index("ix_vehicles_vehicle_type", "vehicles", ["vehicle_type"]); op.create_index("ix_vehicles_active", "vehicles", ["active"])

def downgrade():
    op.drop_table("vehicles"); op.drop_table("courses")

