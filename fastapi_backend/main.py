import logging

# 初始化日志配置（类似 logback.xml）
from logging_config import setup_logging, set_user_id
logger = setup_logging(log_dir='logs', app_name='hydroremind')

from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
from typing import Optional, List
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, String, Integer, Boolean, DateTime, ForeignKey, Numeric, Text
from sqlalchemy.orm import declarative_base
from sqlalchemy.orm import sessionmaker, Session, relationship
from dotenv import load_dotenv
import os
import uuid
import requests
import re

load_dotenv()

SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-change-in-production'
ALGORITHM = 'HS256'
ACCESS_TOKEN_EXPIRE_DAYS = 90

SQLALCHEMY_DATABASE_URL = os.environ.get('DATABASE_URL') or 'mysql+pymysql://root:password@localhost/hydroremind_trae'

engine = create_engine(SQLALCHEMY_DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

class User(Base):
    __tablename__ = 'users'
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(50), nullable=False)
    email = Column(String(120), unique=True, nullable=False)
    password_hash = Column(String(256), nullable=False)
    avatar = Column(String(10), default='💧')
    
    daily_goal = Column(Integer, default=2000)
    cup_size = Column(Integer, default=250)
    reminder_interval = Column(Integer, default=60)
    reminder_enabled = Column(Boolean, default=True)
    
    is_child = Column(Boolean, default=False)
    parent_id = Column(String(36), ForeignKey('users.id'))
    
    family_id = Column(Integer, ForeignKey('family_groups.id'))
    role = Column(String(20), default='member')
    
    last_login = Column(DateTime)
    token_expire = Column(DateTime)
    consecutive_days = Column(Integer, default=0)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    records = relationship('WaterRecord', back_populates='user')

class WaterRecord(Base):
    __tablename__ = 'water_records'
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey('users.id'), nullable=False)
    amount = Column(Integer, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)
    deleted_at = Column(DateTime)
    
    user = relationship('User', back_populates='records')

class FamilyGroup(Base):
    __tablename__ = 'family_groups'

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(50), default='我的家庭')
    invite_code = Column(String(8), unique=True)
    owner_id = Column(String(36), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class FeverRecord(Base):
    __tablename__ = 'fever_records'

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey('users.id'), nullable=False)
    recorder_id = Column(String(36), ForeignKey('users.id'), nullable=False)
    temperature = Column(Numeric(4, 1), nullable=False)
    record_time = Column(DateTime, nullable=False, default=datetime.utcnow)
    medicine = Column(String(100))
    symptoms = Column(String(500))
    notes = Column(Text)
    voice_text = Column(Text)
    record_type = Column(String(10), default='manual')  # 'voice' or 'manual'
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    deleted_at = Column(DateTime)

    user = relationship('User', foreign_keys=[user_id], backref='fever_records')

Base.metadata.create_all(bind=engine)

class UserResponse(BaseModel):
    id: str
    name: str
    email: str
    avatar: str
    daily_goal: int
    cup_size: int
    is_child: bool
    family_id: Optional[int]
    role: str
    consecutive_days: int = 0
    reminder_interval: int = 60
    reminder_enabled: bool = True
    active_hours_start: Optional[str] = '08:00'
    active_hours_end: Optional[str] = '22:00'

    model_config = {'from_attributes': True}

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    user_id: Optional[str] = None

class LoginRequest(BaseModel):
    email: str
    password: str

class RegisterRequest(BaseModel):
    email: str
    password: str
    name: str

class AddRecordRequest(BaseModel):
    amount: int
    user_id: Optional[str] = None

class CreateFamilyRequest(BaseModel):
    name: str = '我的家庭'

class JoinFamilyRequest(BaseModel):
    invite_code: str

class AddMemberRequest(BaseModel):
    name: str
    is_child: bool = False
    daily_goal: int = 1500
    cup_size: int = 200

class AddFeverRecordRequest(BaseModel):
    user_id: str
    temperature: float
    record_time: Optional[str] = None  # ISO datetime string
    medicine: Optional[str] = None
    symptoms: Optional[str] = None
    notes: Optional[str] = None
    voice_text: Optional[str] = None
    record_type: str = 'manual'

class UpdateFeverRecordRequest(BaseModel):
    temperature: Optional[float] = None
    record_time: Optional[str] = None
    medicine: Optional[str] = None
    symptoms: Optional[str] = None
    notes: Optional[str] = None

class FeverRecordResponse(BaseModel):
    id: str
    user_id: str
    recorder_id: str
    temperature: float
    record_time: str
    medicine: Optional[str]
    symptoms: Optional[str]
    notes: Optional[str]
    voice_text: Optional[str]
    record_type: str
    created_at: str
    updated_at: str

    model_config = {'from_attributes': True}

class WechatLoginRequest(BaseModel):
    code: str

oauth2_scheme = OAuth2PasswordBearer(tokenUrl='token')

app = FastAPI(title='HydroRemind API', version='1.0')

app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

@app.middleware('http')
async def log_user_id_middleware(request, call_next):
    user_id = None
    auth_header = request.headers.get('Authorization')
    if auth_header and auth_header.startswith('Bearer '):
        token = auth_header[7:]
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            user_id = payload.get('sub')
        except JWTError:
            pass
    set_user_id(user_id)
    response = await call_next(request)
    return response

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def verify_password(plain_password, hashed_password):
    return check_password_hash(hashed_password, plain_password)

def get_password_hash(password):
    return generate_password_hash(password)

def get_user(db: Session, email: str):
    return db.query(User).filter(User.email == email).first()

def authenticate_user(db: Session, email: str, password: str):
    user = get_user(db, email)
    if not user or not verify_password(password, user.password_hash):
        return False
    return user

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(days=ACCESS_TOKEN_EXPIRE_DAYS)
    to_encode.update({'exp': expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail='无法验证凭据',
        headers={'WWW-Authenticate': 'Bearer'},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get('sub')
        if user_id is None:
            raise credentials_exception
        token_data = TokenData(user_id=user_id)
    except JWTError:
        raise credentials_exception
    user = db.query(User).filter(User.id == token_data.user_id).first()
    if user is None:
        raise credentials_exception
    return user

async def get_current_active_user(current_user: User = Depends(get_current_user)):
    return current_user

@app.post('/token', response_model=Token)
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail='邮箱或密码错误',
            headers={'WWW-Authenticate': 'Bearer'},
        )
    
    now = datetime.utcnow()
    if user.last_login:
        last_login_date = user.last_login.date()
        today = now.date()
        if today > last_login_date:
            if (today - last_login_date).days == 1:
                user.consecutive_days = (user.consecutive_days or 0) + 1
            else:
                user.consecutive_days = 1
            if user.token_expire:
                user.token_expire += timedelta(days=1)
            else:
                user.token_expire = now + timedelta(days=90)
    else:
        user.token_expire = now + timedelta(days=90)
        user.consecutive_days = 1
    
    user.last_login = now
    db.commit()
    
    access_token_expires = timedelta(days=ACCESS_TOKEN_EXPIRE_DAYS)
    access_token = create_access_token(
        data={'sub': user.id}, expires_delta=access_token_expires
    )
    return {'access_token': access_token, 'token_type': 'bearer'}

@app.post('/api/auth/register')
async def register(request: RegisterRequest, db: Session = Depends(get_db)):
    if get_user(db, request.email):
        raise HTTPException(status_code=400, detail='邮箱已被注册')

    hashed_password = get_password_hash(request.password)
    user = User(
        email=request.email,
        password_hash=hashed_password,
        name=request.name
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    
    access_token = create_access_token(data={'sub': user.id})
    return {
        'message': '注册成功',
        'token': access_token,
        'user': UserResponse.model_validate(user)
    }

@app.post('/api/auth/login')
async def login(request: LoginRequest, db: Session = Depends(get_db)):
    user = authenticate_user(db, request.email, request.password)
    if not user:
        raise HTTPException(status_code=401, detail='邮箱或密码错误')
    
    now = datetime.utcnow()
    if user.last_login:
        last_login_date = user.last_login.date()
        today = now.date()
        if today > last_login_date:
            if (today - last_login_date).days == 1:
                user.consecutive_days = (user.consecutive_days or 0) + 1
            else:
                user.consecutive_days = 1
            if user.token_expire:
                user.token_expire += timedelta(days=1)
            else:
                user.token_expire = now + timedelta(days=90)
    else:
        user.token_expire = now + timedelta(days=90)
        user.consecutive_days = 1
    
    user.last_login = now
    db.commit()
    
    access_token = create_access_token(data={'sub': user.id})
    return {
        'message': '登录成功',
        'token': access_token,
        'user': UserResponse.model_validate(user)
    }

@app.get('/api/user/me', response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_active_user)):
    return UserResponse.model_validate(current_user)

@app.post('/api/records')
async def add_record(request: AddRecordRequest,
                    current_user: User = Depends(get_current_active_user),
                    db: Session = Depends(get_db)):
    if request.amount <= 0:
        raise HTTPException(status_code=400, detail='请提供有效的饮水量')

    target_user_id = request.user_id
    if target_user_id and target_user_id != current_user.id:
        target_user = db.query(User).filter(User.id == target_user_id).first()
        if not target_user:
            raise HTTPException(status_code=404, detail='目标用户不存在')
        if not current_user.family_id or current_user.family_id != target_user.family_id:
            raise HTTPException(status_code=403, detail='无权为该用户添加记录')
    else:
        target_user_id = current_user.id
    
    record = WaterRecord(user_id=target_user_id, amount=request.amount)
    db.add(record)
    db.commit()
    db.refresh(record)
    
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    today_total = sum(r.amount for r in db.query(WaterRecord).filter(
        WaterRecord.user_id == target_user_id,
        WaterRecord.timestamp >= today_start,
        WaterRecord.deleted_at.is_(None)
    ).all())
    
    target_user = db.query(User).filter(User.id == target_user_id).first()
    
    return {
        'message': '记录成功',
        'record': {
            'id': record.id,
            'user_id': record.user_id,
            'amount': record.amount,
            'timestamp': record.timestamp.isoformat()
        },
        'today_total': today_total,
        'today_goal': target_user.daily_goal,
        'progress': min(today_total / target_user.daily_goal, 1.0)
    }

@app.get('/api/records/today')
async def get_today_records(user_id: Optional[str] = None,
                           current_user: User = Depends(get_current_active_user),
                           db: Session = Depends(get_db)):
    if user_id and user_id != current_user.id:
        target_user = db.query(User).filter(User.id == user_id).first()
        if not target_user:
            raise HTTPException(status_code=404, detail='用户不存在')
        if not current_user.family_id or current_user.family_id != target_user.family_id:
            raise HTTPException(status_code=403, detail='无权查看该用户记录')
        target_user_id = user_id
    else:
        target_user_id = current_user.id

    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    records = db.query(WaterRecord).filter(
        WaterRecord.user_id == target_user_id,
        WaterRecord.timestamp >= today_start,
        WaterRecord.deleted_at.is_(None)
    ).order_by(WaterRecord.timestamp.desc()).all()

    total = sum(r.amount for r in records)
    target_user = db.query(User).filter(User.id == target_user_id).first()

    # Collect all unique user_ids to batch-load user info
    user_ids = set(r.user_id for r in records)
    users_map = {}
    if user_ids:
        users = db.query(User).filter(User.id.in_(user_ids)).all()
        users_map = {u.id: u for u in users}

    return {
        'records': [{
            'id': r.id,
            'amount': r.amount,
            'timestamp': r.timestamp.isoformat(),
            'cumulative': sum(record.amount for record in records if record.timestamp >= r.timestamp),
            'user_name': users_map[r.user_id].name if r.user_id in users_map else None,
            'user_avatar': users_map[r.user_id].avatar if r.user_id in users_map else '💧'
        } for r in records],  # 时间倒序：最新在前
        'total': total,
        'goal': target_user.daily_goal,
        'progress': min(total / target_user.daily_goal, 1.0),
        'user_name': target_user.name
    }

@app.delete('/api/records/{record_id}')
async def delete_record(record_id: str, current_user: User = Depends(get_current_active_user), 
                       db: Session = Depends(get_db)):
    record = db.query(WaterRecord).filter(
        WaterRecord.id == record_id,
        WaterRecord.user_id == current_user.id
    ).first()
    
    if not record:
        raise HTTPException(status_code=404, detail='记录不存在')
    
    if record.deleted_at:
        raise HTTPException(status_code=400, detail='记录已删除')
    
    record.deleted_at = datetime.utcnow()
    db.commit()

    return {'message': '删除成功'}

@app.get('/api/records/date')
async def get_date_records(date: str, user_id: Optional[str] = None,
                           current_user: User = Depends(get_current_active_user),
                           db: Session = Depends(get_db)):
    if user_id and user_id != current_user.id:
        target_user = db.query(User).filter(User.id == user_id).first()
        if not target_user:
            raise HTTPException(status_code=404, detail='用户不存在')
        if not current_user.family_id or current_user.family_id != target_user.family_id:
            raise HTTPException(status_code=403, detail='无权查看该用户记录')
        target_user_id = user_id
    else:
        target_user_id = current_user.id

    try:
        day = datetime.strptime(date, '%Y-%m-%d')
    except ValueError:
        raise HTTPException(status_code=400, detail='日期格式错误，应为YYYY-MM-DD')

    day_start = datetime(day.year, day.month, day.day, 0, 0, 0)
    day_end = datetime(day.year, day.month, day.day, 23, 59, 59)

    records = db.query(WaterRecord).filter(
        WaterRecord.user_id == target_user_id,
        WaterRecord.timestamp >= day_start,
        WaterRecord.timestamp <= day_end,
        WaterRecord.deleted_at.is_(None)
    ).order_by(WaterRecord.timestamp.asc()).all()

    total = sum(r.amount for r in records)

    return {
        'date': date,
        'records': [{
            'id': r.id,
            'amount': r.amount,
            'timestamp': r.timestamp.isoformat()
        } for r in records],
        'total': total,
        'count': len(records)
    }

@app.get('/api/stats/overview')
async def get_overview(user_id: Optional[str] = None, 
                      current_user: User = Depends(get_current_active_user), 
                      db: Session = Depends(get_db)):
    if user_id and user_id != current_user.id:
        target_user = db.query(User).filter(User.id == user_id).first()
        if not target_user:
            raise HTTPException(status_code=404, detail='用户不存在')
        if not current_user.family_id or current_user.family_id != target_user.family_id:
            raise HTTPException(status_code=403, detail='无权查看该用户统计')
        target_user_id = user_id
    else:
        target_user_id = current_user.id
    
    target_user = db.query(User).filter(User.id == target_user_id).first()
    
    today = datetime.utcnow().date()
    today_start = datetime.combine(today, datetime.min.time())
    today_end = datetime.combine(today, datetime.max.time())
    
    today_records = db.query(WaterRecord).filter(
        WaterRecord.user_id == target_user_id,
        WaterRecord.timestamp >= today_start,
        WaterRecord.timestamp <= today_end,
        WaterRecord.deleted_at.is_(None)
    ).all()
    
    today_total = sum(r.amount for r in today_records)
    
    week_start = today - timedelta(days=today.weekday())
    week_end = week_start + timedelta(days=6)
    week_start_dt = datetime.combine(week_start, datetime.min.time())
    week_end_dt = datetime.combine(week_end, datetime.max.time())
    
    week_records = db.query(WaterRecord).filter(
        WaterRecord.user_id == target_user_id,
        WaterRecord.timestamp >= week_start_dt,
        WaterRecord.timestamp <= week_end_dt,
        WaterRecord.deleted_at.is_(None)
    ).all()
    
    week_total = sum(r.amount for r in week_records)
    week_days_with_records = len(set(r.timestamp.date() for r in week_records))
    
    return {
        'today': {
            'total': today_total,
            'goal': target_user.daily_goal,
            'progress': min(today_total / target_user.daily_goal, 1.0),
            'record_count': len(today_records),
            'completed': today_total >= target_user.daily_goal
        },
        'week': {
            'total': week_total,
            'average': week_total // week_days_with_records if week_days_with_records > 0 else 0,
            'days_with_records': week_days_with_records,
            'goal': target_user.daily_goal
        }
    }

@app.get('/api/stats/weekly')
async def get_weekly_stats(user_id: Optional[str] = None, 
                          current_user: User = Depends(get_current_active_user), 
                          db: Session = Depends(get_db)):
    if user_id and user_id != current_user.id:
        target_user = db.query(User).filter(User.id == user_id).first()
        if not target_user:
            raise HTTPException(status_code=404, detail='用户不存在')
        if not current_user.family_id or current_user.family_id != target_user.family_id:
            raise HTTPException(status_code=403, detail='无权查看该用户统计')
        target_user_id = user_id
    else:
        target_user_id = current_user.id
    
    target_user = db.query(User).filter(User.id == target_user_id).first()
    
    today = datetime.utcnow().date()
    week_start = today - timedelta(days=today.weekday())
    
    daily_stats = []
    achieved_days = 0
    total_intake = 0
    best_day = {'date': None, 'amount': 0}
    
    for i in range(7):
        date = week_start + timedelta(days=i)
        day_start = datetime.combine(date, datetime.min.time())
        day_end = datetime.combine(date, datetime.max.time())
        
        records = db.query(WaterRecord).filter(
            WaterRecord.user_id == target_user_id,
            WaterRecord.timestamp >= day_start,
            WaterRecord.timestamp <= day_end,
            WaterRecord.deleted_at.is_(None)
        ).all()
        
        total = sum(r.amount for r in records)
        achieved = total >= target_user.daily_goal
        
        if achieved:
            achieved_days += 1
        total_intake += total
        
        if total > best_day['amount']:
            best_day = {'date': date.isoformat(), 'amount': total}
        
        daily_stats.append({
            'date': date.isoformat(),
            'day_name': ['周一', '周二', '周三', '周四', '周五', '周六', '周日'][i],
            'total': total,
            'goal': target_user.daily_goal,
            'achieved': achieved,
            'record_count': len(records)
        })
    
    return {
        'week_start': week_start.isoformat(),
        'week_end': (week_start + timedelta(days=6)).isoformat(),
        'daily_stats': daily_stats,
        'summary': {
            'achieved_days': achieved_days,
            'total_days': 7,
            'total': total_intake,
            'average': total_intake // 7,
            'best_day': best_day
        }
    }

@app.get('/api/stats/monthly')
async def get_monthly_stats(year: int, month: int, user_id: Optional[str] = None, 
                           current_user: User = Depends(get_current_active_user), 
                           db: Session = Depends(get_db)):
    if user_id and user_id != current_user.id:
        target_user = db.query(User).filter(User.id == user_id).first()
        if not target_user:
            raise HTTPException(status_code=404, detail='用户不存在')
        if not current_user.family_id or current_user.family_id != target_user.family_id:
            raise HTTPException(status_code=403, detail='无权查看该用户统计')
        target_user_id = user_id
    else:
        target_user_id = current_user.id
    
    target_user = db.query(User).filter(User.id == target_user_id).first()
    
    month_start = datetime(year, month, 1)
    if month == 12:
        month_end = datetime(year + 1, 1, 1) - timedelta(seconds=1)
    else:
        month_end = datetime(year, month + 1, 1) - timedelta(seconds=1)
    
    records = db.query(WaterRecord).filter(
        WaterRecord.user_id == target_user_id,
        WaterRecord.timestamp >= month_start,
        WaterRecord.timestamp <= month_end,
        WaterRecord.deleted_at.is_(None)
    ).all()
    
    from collections import defaultdict
    daily_data = defaultdict(int)
    daily_count = defaultdict(int)
    for record in records:
        date_key = record.timestamp.date().isoformat()
        daily_data[date_key] += record.amount
        daily_count[date_key] += 1
    
    total_intake = sum(daily_data.values())
    days_in_month = (month_end.date() - month_start.date()).days + 1
    achieved_days = sum(1 for total in daily_data.values() if total >= target_user.daily_goal)
    
    calendar_data = []
    for i in range(days_in_month):
        date = month_start.date() + timedelta(days=i)
        date_str = date.isoformat()
        total = daily_data.get(date_str, 0)
        count = daily_count.get(date_str, 0)
        achieved = total >= target_user.daily_goal
        
        calendar_data.append({
            'date': date_str,
            'day': date.day,
            'total': total,
            'count': count,
            'achieved': achieved
        })
    
    return {
        'year': year,
        'month': month,
        'calendar': calendar_data,
        'summary': {
            'total_intake': total_intake,
            'achieved_days': achieved_days,
            'total_days': days_in_month,
            'average_intake': total_intake // days_in_month if days_in_month > 0 else 0
        }
    }

@app.post('/api/family/group')
async def create_family(request: CreateFamilyRequest, current_user: User = Depends(get_current_active_user),
                       db: Session = Depends(get_db)):
    if current_user.family_id:
        raise HTTPException(status_code=400, detail='你已经在某个家庭组中')

    import random
    import string
    invite_code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))

    family = FamilyGroup(name=request.name, invite_code=invite_code, owner_id=current_user.id)
    db.add(family)
    db.flush()
    
    current_user.family_id = family.id
    current_user.role = 'admin'
    db.commit()
    
    return {
        'message': '家庭组创建成功',
        'family': {
            'id': family.id,
            'name': family.name,
            'invite_code': family.invite_code
        }
    }

@app.post('/api/family/join')
async def join_family(request: JoinFamilyRequest, current_user: User = Depends(get_current_active_user),
                     db: Session = Depends(get_db)):
    if current_user.family_id:
        raise HTTPException(status_code=400, detail='你已经在某个家庭组中')

    family = db.query(FamilyGroup).filter(FamilyGroup.invite_code == request.invite_code.upper()).first()
    if not family:
        raise HTTPException(status_code=400, detail='邀请码无效')
    
    current_user.family_id = family.id
    current_user.role = 'member'
    db.commit()
    
    return {
        'message': '加入成功',
        'family': {
            'id': family.id,
            'name': family.name,
            'invite_code': family.invite_code
        }
    }

@app.post('/api/family/members')
async def add_family_member(request: AddMemberRequest, current_user: User = Depends(get_current_active_user),
                            db: Session = Depends(get_db)):
    if not current_user.family_id:
        raise HTTPException(status_code=400, detail='你还未加入任何家庭组')
    if current_user.role != 'admin':
        raise HTTPException(status_code=403, detail='只有管理员可以添加成员')

    # 生成一个随机密码(孩子账户用固定密码,家长可后续修改)
    import secrets
    temp_password = secrets.token_hex(8)
    # 用邮箱前缀保证不重复
    member_email = f"family_{current_user.family_id}_{request.name}@hydroremind.local"

    hashed_password = get_password_hash(temp_password)
    user = User(
        name=request.name,
        email=member_email,
        password_hash=hashed_password,
        is_child=request.is_child,
        daily_goal=request.daily_goal,
        cup_size=request.cup_size,
        family_id=current_user.family_id,
        role='member',
        avatar='👶' if request.is_child else '👤'
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    return {
        'message': '成员添加成功',
        'member': UserResponse.model_validate(user)
    }

@app.get('/api/family/members')
async def get_members(current_user: User = Depends(get_current_active_user),
                     db: Session = Depends(get_db)):
    if not current_user.family_id:
        raise HTTPException(status_code=400, detail='你还未加入任何家庭组')
    
    members = db.query(User).filter(User.family_id == current_user.family_id).all()
    
    return {
        'members': [{
            'id': m.id,
            'name': m.name,
            'avatar': m.avatar,
            'role': m.role,
            'daily_goal': m.daily_goal,
            'is_child': m.is_child
        } for m in members]
    }

@app.get('/api/health')
async def health_check():
    return {'status': 'healthy', 'message': 'HydroRemind API is running'}

# ============ 宝宝发烧记录 API ============

WECHAT_APPID = os.environ.get('WECHAT_APPID', '')
WECHAT_SECRET = os.environ.get('WECHAT_SECRET', '')


def parse_fever_voice_text(text: str) -> dict:
    """规则解析语音文本，提取体温、用药、症状"""
    result = {
        'temperature': None,
        'medicine': None,
        'symptoms': [],
        'time_offset_minutes': 0,  # 相对于当前时间的偏移
        'notes': text,
        'confidence': 0.0
    }

    # 1. 体温提取
    temp_patterns = [
        (r'(\d{2})度(\d)', lambda m: int(m[1]) + int(m[2]) / 10),
        (r'(\d{2})\.(\d)', lambda m: int(m[1]) + int(m[2]) / 10),
        (r'(\d{2})度半', lambda m: int(m[1]) + 0.5),
        (r'(\d{2})度', lambda m: int(m[1])),
        (r'三十([八九])度', lambda m: 38 + (1 if m[1] == '九' else 0)),
    ]
    for pattern, extractor in temp_patterns:
        m = re.search(pattern, text)
        if m:
            t = extractor(m)
            if 34 <= t <= 43:
                result['temperature'] = t
                result['confidence'] += 0.4
                break

    if result['temperature'] is None:
        if '低烧' in text:
            result['temperature'] = 37.8
            result['confidence'] += 0.15
        elif '高烧' in text:
            result['temperature'] = 39.0
            result['confidence'] += 0.15
        elif '退烧' in text:
            result['temperature'] = 36.8
            result['confidence'] += 0.15
        elif '发烧' in text:
            result['temperature'] = 38.5  # heuristic default
            result['confidence'] += 0.1

    # 2. 用药提取
    medicine_map = {
        '布洛芬': ['布洛芬', '美林'],
        '对乙酰氨基酚': ['对乙酰', '泰诺林', '扑热息痛'],
        '退热栓': ['退热栓', '退烧栓', '塞的药', '栓剂'],
        '退烧药': ['退烧药', '退热药'],
    }
    for med_name, keywords in medicine_map.items():
        for kw in keywords:
            if kw in text:
                result['medicine'] = med_name
                result['confidence'] += 0.2
                break
        if result['medicine']:
            break

    # 3. 症状提取
    symptom_keywords = {
        '咳嗽': ['咳嗽'],
        '流鼻涕': ['流鼻涕', '鼻塞'],
        '精神不佳': ['精神不好', '没精神', '蔫', '嗜睡'],
        '食欲不振': ['没胃口', '不吃', '食欲不振'],
        '腹泻': ['拉肚子', '腹泻'],
        '呕吐': ['吐了', '呕吐'],
    }
    for symptom, keywords in symptom_keywords.items():
        for kw in keywords:
            if kw in text:
                result['symptoms'].append(symptom)
                result['confidence'] += 0.1
                break

    # 4. 时间偏移提取
    time_patterns = [
        (r'(\d+)个小时?前', lambda m: int(m[1]) * 60),
        (r'(\d+)分钟前', lambda m: int(m[1])),
        (r'凌晨(\d+)点', lambda m: None),  # handled specially
        (r'昨晚|昨天晚上', lambda m: None),
        (r'刚才|刚刚|现在', lambda m: 0),
    ]
    if '凌晨' in text:
        m = re.search(r'凌晨(\d+)点', text)
        if m:
            hour = int(m[1])
            now = datetime.utcnow()
            target = now.replace(hour=hour - 8, minute=0, second=0, microsecond=0)
            if target > now:
                target -= timedelta(days=1)
            result['time_offset_minutes'] = (now - target).total_seconds() / 60
    elif '昨晚' in text or '昨天晚上' in text:
        m = re.search(r'(\d+)点', text)
        if m:
            hour = int(m[1])
            now = datetime.utcnow()
            yesterday = (now - timedelta(days=1)).replace(
                hour=hour - 8, minute=0, second=0, microsecond=0)
            result['time_offset_minutes'] = (now - yesterday).total_seconds() / 60
    else:
        for pattern, extractor in time_patterns:
            m = re.search(pattern, text)
            if m:
                offset = extractor(m)
                if offset is not None:
                    result['time_offset_minutes'] = offset
                    break

    return result


@app.post('/api/auth/wechat-login')
async def wechat_login(request: WechatLoginRequest, db: Session = Depends(get_db)):
    if not WECHAT_APPID or not WECHAT_SECRET:
        raise HTTPException(status_code=500, detail='微信小程序配置未设置')

    # 调用微信接口换取 openid
    wx_url = 'https://api.weixin.qq.com/sns/jscode2session'
    params = {
        'appid': WECHAT_APPID,
        'secret': WECHAT_SECRET,
        'js_code': request.code,
        'grant_type': 'authorization_code'
    }
    wx_resp = requests.get(wx_url, params=params, timeout=10)
    wx_data = wx_resp.json()

    if 'errcode' in wx_data and wx_data['errcode'] != 0:
        logger.error(f"WeChat login failed: {wx_data}")
        raise HTTPException(status_code=400, detail=f'微信登录失败: {wx_data.get("errmsg", "未知错误")}')

    openid = wx_data['openid']
    unionid = wx_data.get('unionid')

    # 查找已有用户
    user = db.query(User).filter(User.wechat_openid == openid).first()
    if not user:
        # 新用户，自动注册
        user = User(
            email=f'wx_{openid[:16]}@wechat.local',
            password_hash='',
            name='宝宝家长',
            wechat_openid=openid,
            wechat_unionid=unionid,
            avatar='👨‍👩‍👧'
        )
        db.add(user)
        db.flush()

    # 更新 unionid
    if unionid and not user.wechat_unionid:
        user.wechat_unionid = unionid

    now = datetime.utcnow()
    user.last_login = now
    db.commit()

    access_token = create_access_token(data={'sub': user.id})
    return {
        'message': '登录成功',
        'token': access_token,
        'user': UserResponse.model_validate(user)
    }


@app.post('/api/fever/records')
async def add_fever_record(
    request: AddFeverRecordRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    # 验证目标用户（孩子）与当前用户在同一家庭
    target_user = db.query(User).filter(User.id == request.user_id).first()
    if not target_user:
        raise HTTPException(status_code=404, detail='用户不存在')
    if not current_user.family_id or current_user.family_id != target_user.family_id:
        raise HTTPException(status_code=403, detail='无权为该用户添加记录')

    record_time = datetime.utcnow()
    if request.record_time:
        try:
            record_time = datetime.fromisoformat(request.record_time)
        except ValueError:
            raise HTTPException(status_code=400, detail='时间格式错误')

    record = FeverRecord(
        user_id=request.user_id,
        recorder_id=current_user.id,
        temperature=request.temperature,
        record_time=record_time,
        medicine=request.medicine,
        symptoms=request.symptoms,
        notes=request.notes,
        voice_text=request.voice_text,
        record_type=request.record_type
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return {
        'message': '记录成功',
        'record': {
            'id': record.id,
            'user_id': record.user_id,
            'recorder_id': record.recorder_id,
            'temperature': float(record.temperature),
            'record_time': record.record_time.isoformat(),
            'medicine': record.medicine,
            'symptoms': record.symptoms,
            'notes': record.notes,
            'voice_text': record.voice_text,
            'record_type': record.record_type,
            'created_at': record.created_at.isoformat(),
            'updated_at': record.updated_at.isoformat()
        }
    }


@app.get('/api/fever/records/{child_id}')
async def get_fever_records(
    child_id: str,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    page: int = 1,
    page_size: int = 50,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    target_user = db.query(User).filter(User.id == child_id).first()
    if not target_user:
        raise HTTPException(status_code=404, detail='用户不存在')
    if not current_user.family_id or current_user.family_id != target_user.family_id:
        raise HTTPException(status_code=403, detail='无权查看该用户记录')

    query = db.query(FeverRecord).filter(
        FeverRecord.user_id == child_id,
        FeverRecord.deleted_at.is_(None)
    )

    if from_date:
        try:
            from_dt = datetime.fromisoformat(from_date)
            query = query.filter(FeverRecord.record_time >= from_dt)
        except ValueError:
            raise HTTPException(status_code=400, detail='from_date 格式错误')

    if to_date:
        try:
            to_dt = datetime.fromisoformat(to_date)
            query = query.filter(FeverRecord.record_time <= to_dt)
        except ValueError:
            raise HTTPException(status_code=400, detail='to_date 格式错误')

    total = query.count()
    records = query.order_by(FeverRecord.record_time.desc()).offset(
        (page - 1) * page_size).limit(page_size).all()

    return {
        'records': [{
            'id': r.id,
            'user_id': r.user_id,
            'recorder_id': r.recorder_id,
            'temperature': float(r.temperature),
            'record_time': r.record_time.isoformat(),
            'medicine': r.medicine,
            'symptoms': r.symptoms,
            'notes': r.notes,
            'voice_text': r.voice_text,
            'record_type': r.record_type,
            'created_at': r.created_at.isoformat(),
            'updated_at': r.updated_at.isoformat()
        } for r in records],
        'total': total,
        'page': page,
        'page_size': page_size,
        'has_more': page * page_size < total,
        'child_name': target_user.name
    }


@app.get('/api/fever/records/{child_id}/export-text')
async def export_fever_text(
    child_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    target_user = db.query(User).filter(User.id == child_id).first()
    if not target_user:
        raise HTTPException(status_code=404, detail='用户不存在')
    if not current_user.family_id or current_user.family_id != target_user.family_id:
        raise HTTPException(status_code=403, detail='无权查看')

    records = db.query(FeverRecord).filter(
        FeverRecord.user_id == child_id,
        FeverRecord.deleted_at.is_(None)
    ).order_by(FeverRecord.record_time.desc()).all()

    if not records:
        return {'text': f'{target_user.name} 暂无发烧记录'}

    lines = [f"【{target_user.name} 发烧记录】", ""]

    temps = [float(r.temperature) for r in records]
    max_temp = max(temps)
    min_temp = min(temps)
    now = datetime.utcnow()
    first_record_time = records[-1].record_time

    lines.append(f"记录时间范围：{first_record_time.strftime('%m月%d日 %H:%M')} 至 {now.strftime('%m月%d日 %H:%M')}")
    lines.append(f"最高体温：{max_temp}°C  最低体温：{min_temp}°C")
    lines.append(f"共记录 {len(records)} 次")
    lines.append("")

    from collections import defaultdict
    grouped = defaultdict(list)
    for r in records:
        date_key = r.record_time.strftime('%m月%d日')
        grouped[date_key].append(r)

    for date_key in sorted(grouped.keys(), reverse=True):
        lines.append(f"--- {date_key} ---")
        for r in grouped[date_key]:
            temp_str = f"{float(r.temperature)}°C"
            temp_mark = ""
            if float(r.temperature) >= 38.5:
                temp_str = f"🔴 {temp_str}"
                temp_mark = "(高烧)"
            elif float(r.temperature) >= 37.3:
                temp_str = f"🟡 {temp_str}"
                temp_mark = "(低烧)"
            else:
                temp_str = f"🟢 {temp_str}"

            time_str = r.record_time.strftime('%H:%M')
            parts = [f"  {time_str}  {temp_str} {temp_mark}"]
            if r.medicine:
                parts.append(f"用药：{r.medicine}")
            if r.symptoms:
                parts.append(f"症状：{r.symptoms}")
            if r.notes:
                parts.append(f"备注：{r.notes}")
            lines.append("  ".join(parts))
        lines.append("")

    return {'text': "\n".join(lines)}

@app.get('/api/fever/records/{child_id}/{record_id}')
async def get_fever_record_detail(
    child_id: str,
    record_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    target_user = db.query(User).filter(User.id == child_id).first()
    if not target_user:
        raise HTTPException(status_code=404, detail='用户不存在')
    if not current_user.family_id or current_user.family_id != target_user.family_id:
        raise HTTPException(status_code=403, detail='无权查看')

    record = db.query(FeverRecord).filter(
        FeverRecord.id == record_id,
        FeverRecord.user_id == child_id,
        FeverRecord.deleted_at.is_(None)
    ).first()
    if not record:
        raise HTTPException(status_code=404, detail='记录不存在')

    return {
        'id': record.id,
        'user_id': record.user_id,
        'recorder_id': record.recorder_id,
        'temperature': float(record.temperature),
        'record_time': record.record_time.isoformat(),
        'medicine': record.medicine,
        'symptoms': record.symptoms,
        'notes': record.notes,
        'voice_text': record.voice_text,
        'record_type': record.record_type,
        'created_at': record.created_at.isoformat(),
        'updated_at': record.updated_at.isoformat()
    }


@app.put('/api/fever/records/{child_id}/{record_id}')
async def update_fever_record(
    child_id: str,
    record_id: str,
    request: UpdateFeverRecordRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    record = db.query(FeverRecord).filter(
        FeverRecord.id == record_id,
        FeverRecord.user_id == child_id,
        FeverRecord.deleted_at.is_(None)
    ).first()
    if not record:
        raise HTTPException(status_code=404, detail='记录不存在')

    # Only the recorder or family admin can edit
    is_family_admin = (
        current_user.family_id == record.user.family_id
        and current_user.role == 'admin'
    )
    if record.recorder_id != current_user.id and not is_family_admin:
        raise HTTPException(status_code=403, detail='无权修改此记录')

    if request.temperature is not None:
        record.temperature = request.temperature
    if request.record_time is not None:
        try:
            record.record_time = datetime.fromisoformat(request.record_time)
        except ValueError:
            raise HTTPException(status_code=400, detail='时间格式错误')
    if request.medicine is not None:
        record.medicine = request.medicine
    if request.symptoms is not None:
        record.symptoms = request.symptoms
    if request.notes is not None:
        record.notes = request.notes

    db.commit()
    db.refresh(record)

    return {
        'message': '更新成功',
        'record': {
            'id': record.id,
            'temperature': float(record.temperature),
            'record_time': record.record_time.isoformat(),
            'medicine': record.medicine,
            'symptoms': record.symptoms,
            'notes': record.notes,
            'voice_text': record.voice_text,
            'record_type': record.record_type
        }
    }


@app.delete('/api/fever/records/{child_id}/{record_id}')
async def delete_fever_record(
    child_id: str,
    record_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    record = db.query(FeverRecord).filter(
        FeverRecord.id == record_id,
        FeverRecord.user_id == child_id,
        FeverRecord.deleted_at.is_(None)
    ).first()
    if not record:
        raise HTTPException(status_code=404, detail='记录不存在')

    # Only the recorder or family admin can delete
    is_family_admin = (
        current_user.family_id == record.user.family_id
        and current_user.role == 'admin'
    )
    if record.recorder_id != current_user.id and not is_family_admin:
        raise HTTPException(status_code=403, detail='无权删除此记录')

    record.deleted_at = datetime.utcnow()
    db.commit()

    return {'message': '删除成功'}


@app.get('/api/fever/stats/{child_id}/current')
async def get_fever_current_status(
    child_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    target_user = db.query(User).filter(User.id == child_id).first()
    if not target_user:
        raise HTTPException(status_code=404, detail='用户不存在')
    if not current_user.family_id or current_user.family_id != target_user.family_id:
        raise HTTPException(status_code=403, detail='无权查看')

    records = db.query(FeverRecord).filter(
        FeverRecord.user_id == child_id,
        FeverRecord.deleted_at.is_(None)
    ).order_by(FeverRecord.record_time.desc()).all()

    if not records:
        return {
            'has_active_fever': False,
            'latest_temperature': None,
            'latest_record_time': None,
            'fever_start_time': None,
            'fever_duration_hours': 0,
            'trend': 'unknown',
            'total_records': 0
        }

    latest = records[0]
    fever_threshold = 37.3
    has_fever = float(latest.temperature) >= fever_threshold
    trend = 'stable'

    if has_fever:
        fever_records = [r for r in records if float(r.temperature) >= fever_threshold]
        if len(fever_records) >= 2:
            temps = [float(r.temperature) for r in fever_records[:3]]
            if len(temps) >= 2:
                if temps[0] > temps[1]:
                    trend = 'falling'
                elif temps[0] < temps[1]:
                    trend = 'rising'
                else:
                    trend = 'stable'

        fever_start = fever_records[-1].record_time
        fever_duration = (latest.record_time - fever_start).total_seconds() / 3600
    else:
        fever_start = None
        fever_duration = 0

    return {
        'has_active_fever': has_fever,
        'latest_temperature': float(latest.temperature),
        'latest_record_time': latest.record_time.isoformat(),
        'fever_start_time': fever_start.isoformat() if fever_start else None,
        'fever_duration_hours': round(fever_duration, 1),
        'trend': trend,
        'total_records': len(records),
        'child_name': target_user.name
    }


@app.get('/api/fever/stats/{child_id}/chart')
async def get_fever_chart_data(
    child_id: str,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    target_user = db.query(User).filter(User.id == child_id).first()
    if not target_user:
        raise HTTPException(status_code=404, detail='用户不存在')
    if not current_user.family_id or current_user.family_id != target_user.family_id:
        raise HTTPException(status_code=403, detail='无权查看')

    query = db.query(FeverRecord).filter(
        FeverRecord.user_id == child_id,
        FeverRecord.deleted_at.is_(None)
    )

    # Default: last 7 days
    if not from_date:
        from_dt = datetime.utcnow() - timedelta(days=7)
    else:
        try:
            from_dt = datetime.fromisoformat(from_date)
        except ValueError:
            raise HTTPException(status_code=400, detail='from_date 格式错误')

    if not to_date:
        to_dt = datetime.utcnow()
    else:
        try:
            to_dt = datetime.fromisoformat(to_date)
        except ValueError:
            raise HTTPException(status_code=400, detail='to_date 格式错误')

    query = query.filter(
        FeverRecord.record_time >= from_dt,
        FeverRecord.record_time <= to_dt
    )
    records = query.order_by(FeverRecord.record_time.asc()).all()

    return {
        'child_name': target_user.name,
        'data_points': [{
            'time': r.record_time.isoformat(),
            'temperature': float(r.temperature),
            'medicine': r.medicine
        } for r in records]
    }


@app.post('/api/fever/speech-to-text')
async def fever_speech_to_text(
    current_user: User = Depends(get_current_active_user)
):
    """接收音频并返回语音识别+规则解析结果。
    腾讯云ASR需要额外配置，MVP阶段先返回占位符，
    前端可以先用微信插件做语音识别，把文字发给后端解析。
    """
    # 如果配置了腾讯云ASR，则调用ASR API
    # MVP阶段：前端直接用微信语音识别插件得到文字
    # 后端主要做解析
    return {
        'message': '语音识别服务暂未配置，请使用文字输入或等待后续更新',
        'usage': 'POST audio file as multipart/form-data with key "audio"'
    }


if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='0.0.0.0', port=5000)