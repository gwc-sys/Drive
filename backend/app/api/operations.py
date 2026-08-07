import uuid
from datetime import date
from fastapi import APIRouter,Depends
from sqlalchemy.ext.asyncio import AsyncSession
from ..database import get_db
from ..models import Role,User
from ..schemas import ClassCreate,ClassOut,ClassUpdate,DashboardSummary,SubscriptionCreate,SubscriptionOut,SubscriptionUpdate,TodayClass
from ..security import require_roles
from ..services.operations import OperationsService
router=APIRouter(prefix="/api/v1",tags=["Operations"])
read=require_roles(Role.super_admin,Role.owner,Role.receptionist,Role.instructor);write=require_roles(Role.super_admin,Role.owner,Role.receptionist)
@router.get("/subscriptions",response_model=list[SubscriptionOut])
async def subscriptions(user:User=Depends(read),db:AsyncSession=Depends(get_db)):return await OperationsService(db).subscriptions(user)
@router.post("/subscriptions",response_model=SubscriptionOut,status_code=201)
async def create_subscription(body:SubscriptionCreate,user:User=Depends(write),db:AsyncSession=Depends(get_db)):return await OperationsService(db).create_subscription(user,body)
@router.put("/subscriptions/{entity_id}",response_model=SubscriptionOut)
async def update_subscription(entity_id:uuid.UUID,body:SubscriptionUpdate,user:User=Depends(write),db:AsyncSession=Depends(get_db)):return await OperationsService(db).update_subscription(user,entity_id,body)
@router.get("/classes",response_model=list[ClassOut])
async def classes(day:date|None=None,user:User=Depends(read),db:AsyncSession=Depends(get_db)):return await OperationsService(db).classes(user,day)
@router.get("/classes/today",response_model=list[TodayClass])
async def today(user:User=Depends(read),db:AsyncSession=Depends(get_db)):return await OperationsService(db).today(user)
@router.post("/classes",response_model=ClassOut,status_code=201)
async def create_class(body:ClassCreate,user:User=Depends(write),db:AsyncSession=Depends(get_db)):return await OperationsService(db).create_class(user,body)
@router.put("/classes/{entity_id}",response_model=ClassOut)
async def update_class(entity_id:uuid.UUID,body:ClassUpdate,user:User=Depends(write),db:AsyncSession=Depends(get_db)):return await OperationsService(db).update_class(user,entity_id,body)
@router.get("/dashboard/summary",response_model=DashboardSummary)
async def summary(user:User=Depends(read),db:AsyncSession=Depends(get_db)):return await OperationsService(db).summary(user)

