from datetime import date, datetime
import uuid
from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from ..models import Attendance, AttendanceStatus, AuditLog, ClassSchedule, Course, Student, Subscription, User, Vehicle
from ..schemas import ClassCreate, ClassUpdate, SubscriptionCreate, SubscriptionUpdate

class OperationsService:
    def __init__(self, db: AsyncSession): self.db = db
    async def _owned(self, model, entity_id, branch_id, label):
        item = await self.db.scalar(select(model).where(model.id == entity_id, model.branch_id == branch_id))
        if not item: raise HTTPException(status.HTTP_404_NOT_FOUND, f"{label} not found")
        return item
    def _audit(self, user, action, entity, entity_id): self.db.add(AuditLog(branch_id=user.branch_id, user_id=user.id, action=action, entity=entity, entity_id=entity_id))

    async def subscriptions(self, user):
        return list((await self.db.scalars(select(Subscription).where(Subscription.branch_id == user.branch_id).order_by(Subscription.created_at.desc()))).all())
    async def create_subscription(self, user: User, body: SubscriptionCreate):
        if body.completed_sessions > body.total_sessions: raise HTTPException(422, "Completed sessions cannot exceed total sessions")
        await self._owned(Student, body.student_id, user.branch_id, "Student"); await self._owned(Course, body.course_id, user.branch_id, "Course")
        if body.vehicle_id: await self._owned(Vehicle, body.vehicle_id, user.branch_id, "Vehicle")
        item = Subscription(branch_id=user.branch_id, **body.model_dump()); self.db.add(item); await self.db.flush(); self._audit(user,"subscription.created","subscription",item.id); await self.db.commit(); await self.db.refresh(item); return item
    async def update_subscription(self, user, entity_id, body: SubscriptionUpdate):
        item=await self._owned(Subscription,entity_id,user.branch_id,"Subscription"); changes=body.model_dump(exclude_unset=True)
        total=changes.get("total_sessions",item.total_sessions); done=changes.get("completed_sessions",item.completed_sessions)
        if done>total: raise HTTPException(422,"Completed sessions cannot exceed total sessions")
        for k,v in changes.items(): setattr(item,k,v)
        self._audit(user,"subscription.updated","subscription",item.id); await self.db.commit(); await self.db.refresh(item); return item
    async def classes(self,user,day=None):
        q=select(ClassSchedule).where(ClassSchedule.branch_id==user.branch_id)
        if day:q=q.where(ClassSchedule.scheduled_date==day)
        return list((await self.db.scalars(q.order_by(ClassSchedule.scheduled_date,ClassSchedule.start_time))).all())
    async def create_class(self,user,body:ClassCreate):
        if body.end_time<=body.start_time: raise HTTPException(422,"End time must be after start time")
        student=await self._owned(Student,body.student_id,user.branch_id,"Student"); await self._owned(Course,body.course_id,user.branch_id,"Course"); await self._owned(Vehicle,body.vehicle_id,user.branch_id,"Vehicle"); sub=await self._owned(Subscription,body.subscription_id,user.branch_id,"Subscription")
        if sub.student_id!=student.id: raise HTTPException(422,"Subscription does not belong to student")
        item=ClassSchedule(branch_id=user.branch_id,**body.model_dump());self.db.add(item);await self.db.flush();self._audit(user,"class.scheduled","class_schedule",item.id);await self.db.commit();await self.db.refresh(item);return item
    async def update_class(self,user,entity_id,body:ClassUpdate):
        item=await self._owned(ClassSchedule,entity_id,user.branch_id,"Class"); changes=body.model_dump(exclude_unset=True)
        start=changes.get("start_time",item.start_time);end=changes.get("end_time",item.end_time)
        if end<=start: raise HTTPException(422,"End time must be after start time")
        for k,v in changes.items():setattr(item,k,v)
        self._audit(user,"class.updated","class_schedule",item.id);await self.db.commit();await self.db.refresh(item);return item
    async def today(self,user):
        day=date.today(); q=(select(ClassSchedule,Student,Vehicle,Course,Subscription,Attendance.status,Attendance.id).join(Student,Student.id==ClassSchedule.student_id).join(Vehicle,Vehicle.id==ClassSchedule.vehicle_id).join(Course,Course.id==ClassSchedule.course_id).join(Subscription,Subscription.id==ClassSchedule.subscription_id).outerjoin(Attendance,(Attendance.class_schedule_id==ClassSchedule.id)&(Attendance.attendance_date==day)).where(ClassSchedule.branch_id==user.branch_id,ClassSchedule.scheduled_date==day,ClassSchedule.status=="scheduled").order_by(ClassSchedule.start_time))
        rows=(await self.db.execute(q)).all();return [{"id":c.id,"student_id":s.id,"student_name":s.full_name,"initials":"".join(x[0] for x in s.full_name.split()[:2]).upper(),"vehicle_id":v.id,"vehicle_name":v.name,"course_name":co.name,"time":c.start_time,"completed_sessions":sub.completed_sessions,"total_sessions":sub.total_sessions,"attendance_status":att,"attendance_id":att_id} for c,s,v,co,sub,att,att_id in rows]
    async def summary(self,user):
        day=date.today(); active=await self.db.scalar(select(func.count(Student.id)).where(Student.branch_id==user.branch_id,Student.active.is_(True))) or 0
        classes=await self.db.scalar(select(func.count(ClassSchedule.id)).where(ClassSchedule.branch_id==user.branch_id,ClassSchedule.scheduled_date==day,ClassSchedule.status=="scheduled")) or 0
        present=await self.db.scalar(select(func.count(Attendance.id)).where(Attendance.branch_id==user.branch_id,Attendance.attendance_date==day,Attendance.status==AttendanceStatus.present)) or 0
        value=await self.db.scalar(select(func.coalesce(func.sum(Subscription.price),0)).where(Subscription.branch_id==user.branch_id,Subscription.status=="active")) or 0
        now=datetime.now().time(); next_time=await self.db.scalar(select(func.min(ClassSchedule.start_time)).where(ClassSchedule.branch_id==user.branch_id,ClassSchedule.scheduled_date==day,ClassSchedule.status=="scheduled",ClassSchedule.start_time>=now))
        return {"active_students":active,"present_today":present,"scheduled_students":classes,"total_classes_today":classes,"active_plan_value":value,"next_class_time":next_time}
