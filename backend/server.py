from fastapi import FastAPI, APIRouter, HTTPException, Response, Cookie, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict, EmailStr, field_validator
from typing import List, Optional
import uuid
from datetime import datetime, timezone, timedelta, date
import bcrypt
import jwt
from dateutil.relativedelta import relativedelta

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# JWT Configuration
JWT_SECRET = os.environ.get('JWT_SECRET', 'your-secret-key-change-in-production')
JWT_ALGORITHM = 'HS256'
JWT_EXPIRATION_DAYS = 7

# Create the main app
app = FastAPI()
api_router = APIRouter(prefix="/api")
security = HTTPBearer(auto_error=False)

# ============ MODELS ============

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    
    @field_validator('password')
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters')
        if not any(c.isupper() for c in v):
            raise ValueError('Password must include an uppercase letter')
        if not any(c.islower() for c in v):
            raise ValueError('Password must include a lowercase letter')
        if not any(c.isdigit() for c in v):
            raise ValueError('Password must include a number')
        if not any(c in '!@#$%^&*()_+-=[]{}|;:,.<>?' for c in v):
            raise ValueError('Password must include a special character')
        return v

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: str
    email: str
    created_at: str

class ClientCreate(BaseModel):
    client_name: str
    notes: Optional[str] = None
    followup_cadence: str
    specific_date: Optional[str] = None
    
    @field_validator('client_name')
    def validate_client_name(cls, v):
        if not v or not v.strip():
            raise ValueError('Client name is required')
        if len(v) > 200:
            raise ValueError('Client name must be less than 200 characters')
        return v.strip()
    
    @field_validator('followup_cadence')
    def validate_cadence(cls, v):
        valid_cadences = ['specific_day', 'weekly', 'monthly', 'quarterly']
        if v not in valid_cadences:
            raise ValueError(f'Invalid cadence. Must be one of: {valid_cadences}')
        return v

class ClientUpdate(BaseModel):
    client_name: Optional[str] = None
    notes: Optional[str] = None
    followup_cadence: Optional[str] = None
    specific_date: Optional[str] = None

class ClientResponse(BaseModel):
    id: str
    user_id: str
    client_name: str
    notes: Optional[str] = None
    followup_cadence: str
    specific_date: Optional[str] = None
    last_followup_date: Optional[str] = None
    next_followup_date: Optional[str] = None
    is_active: bool
    created_at: str
    updated_at: str

class FollowupLog(BaseModel):
    notes: Optional[str] = None

class FollowupResponse(BaseModel):
    client: ClientResponse
    message: str

# ============ UTILITY FUNCTIONS ============

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt(10)).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def create_jwt_token(user_id: str, email: str) -> str:
    payload = {
        'userId': user_id,
        'email': email,
        'exp': datetime.now(timezone.utc) + timedelta(days=JWT_EXPIRATION_DAYS),
        'iat': datetime.now(timezone.utc)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

def decode_jwt_token(token: str) -> dict:
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail='Token expired')
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail='Invalid token')

def calculate_next_followup_date(cadence: str, specific_date_str: Optional[str] = None) -> str:
    today = datetime.now(timezone.utc).date()
    
    if cadence == 'specific_day':
        if not specific_date_str:
            raise ValueError('Specific date required for specific_day cadence')
        return specific_date_str
    elif cadence == 'weekly':
        next_date = today + timedelta(days=7)
    elif cadence == 'monthly':
        next_date = today + relativedelta(months=1)
    elif cadence == 'quarterly':
        next_date = today + relativedelta(months=3)
    else:
        raise ValueError(f'Invalid cadence: {cadence}')
    
    return next_date.isoformat()

# ============ AUTH MIDDLEWARE ============

async def get_current_user(token: Optional[str] = Cookie(None, alias="token")):
    if not token:
        raise HTTPException(status_code=401, detail='Not authenticated')
    
    payload = decode_jwt_token(token)
    user_id = payload.get('userId')
    
    user = await db.users.find_one({'id': user_id}, {'_id': 0})
    if not user:
        raise HTTPException(status_code=401, detail='User not found')
    
    return user

# ============ AUTH ENDPOINTS ============

@api_router.post("/auth/signup", response_model=UserResponse)
async def signup(user_data: UserCreate, response: Response):
    # Check if user exists
    existing_user = await db.users.find_one({'email': user_data.email.lower()}, {'_id': 0})
    if existing_user:
        raise HTTPException(status_code=409, detail='Email already registered')
    
    # Create user
    user_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    user_doc = {
        'id': user_id,
        'email': user_data.email.lower(),
        'password_hash': hash_password(user_data.password),
        'created_at': now,
        'updated_at': now
    }
    
    await db.users.insert_one(user_doc)
    
    # Create JWT and set cookie
    token = create_jwt_token(user_id, user_data.email)
    response.set_cookie(
        key='token',
        value=token,
        httponly=True,
        secure=os.environ.get('NODE_ENV') == 'production',
        samesite='lax',
        max_age=JWT_EXPIRATION_DAYS * 24 * 60 * 60
    )
    
    return UserResponse(
        id=user_id,
        email=user_data.email,
        created_at=now
    )

@api_router.post("/auth/login", response_model=UserResponse)
async def login(credentials: UserLogin, response: Response):
    # Find user
    user = await db.users.find_one({'email': credentials.email.lower()}, {'_id': 0})
    if not user:
        raise HTTPException(status_code=401, detail='Invalid email or password')
    
    # Verify password
    if not verify_password(credentials.password, user['password_hash']):
        raise HTTPException(status_code=401, detail='Invalid email or password')
    
    # Create JWT and set cookie
    token = create_jwt_token(user['id'], user['email'])
    response.set_cookie(
        key='token',
        value=token,
        httponly=True,
        secure=os.environ.get('NODE_ENV') == 'production',
        samesite='lax',
        max_age=JWT_EXPIRATION_DAYS * 24 * 60 * 60
    )
    
    return UserResponse(
        id=user['id'],
        email=user['email'],
        created_at=user['created_at']
    )

@api_router.post("/auth/logout")
async def logout(response: Response):
    response.delete_cookie(key='token')
    return {'message': 'Logged out successfully'}

@api_router.get("/auth/me", response_model=UserResponse)
async def get_me(current_user: dict = Depends(get_current_user)):
    return UserResponse(
        id=current_user['id'],
        email=current_user['email'],
        created_at=current_user['created_at']
    )

# ============ CLIENT ENDPOINTS ============

@api_router.get("/clients", response_model=List[ClientResponse])
async def get_clients(current_user: dict = Depends(get_current_user)):
    clients = await db.clients.find(
        {'user_id': current_user['id']},
        {'_id': 0}
    ).sort('created_at', 1).to_list(1000)
    
    return clients

@api_router.get("/clients/today", response_model=List[ClientResponse])
async def get_today_clients(current_user: dict = Depends(get_current_user)):
    today = datetime.now(timezone.utc).date().isoformat()
    
    clients = await db.clients.find(
        {
            'user_id': current_user['id'],
            'next_followup_date': today,
            'is_active': True
        },
        {'_id': 0}
    ).sort('created_at', 1).to_list(1000)
    
    return clients

@api_router.post("/clients", response_model=ClientResponse)
async def create_client(client_data: ClientCreate, current_user: dict = Depends(get_current_user)):
    # Calculate next followup date
    next_followup_date = calculate_next_followup_date(
        client_data.followup_cadence,
        client_data.specific_date
    )
    
    client_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    client_doc = {
        'id': client_id,
        'user_id': current_user['id'],
        'client_name': client_data.client_name,
        'notes': client_data.notes,
        'followup_cadence': client_data.followup_cadence,
        'specific_date': client_data.specific_date,
        'last_followup_date': None,
        'next_followup_date': next_followup_date,
        'is_active': True,
        'created_at': now,
        'updated_at': now
    }
    
    await db.clients.insert_one(client_doc)
    
    return ClientResponse(**client_doc)

@api_router.put("/clients/{client_id}", response_model=ClientResponse)
async def update_client(
    client_id: str,
    client_data: ClientUpdate,
    current_user: dict = Depends(get_current_user)
):
    # Find existing client
    existing_client = await db.clients.find_one(
        {'id': client_id, 'user_id': current_user['id']},
        {'_id': 0}
    )
    
    if not existing_client:
        raise HTTPException(status_code=404, detail='Client not found')
    
    # Build update document
    update_data = {}
    if client_data.client_name is not None:
        update_data['client_name'] = client_data.client_name.strip()
    if client_data.notes is not None:
        update_data['notes'] = client_data.notes
    if client_data.followup_cadence is not None:
        update_data['followup_cadence'] = client_data.followup_cadence
        # Recalculate next followup date if cadence changed
        update_data['next_followup_date'] = calculate_next_followup_date(
            client_data.followup_cadence,
            client_data.specific_date
        )
    if client_data.specific_date is not None:
        update_data['specific_date'] = client_data.specific_date
    
    update_data['updated_at'] = datetime.now(timezone.utc).isoformat()
    
    # Update client
    await db.clients.update_one(
        {'id': client_id, 'user_id': current_user['id']},
        {'$set': update_data}
    )
    
    # Fetch updated client
    updated_client = await db.clients.find_one(
        {'id': client_id},
        {'_id': 0}
    )
    
    return ClientResponse(**updated_client)

@api_router.delete("/clients/{client_id}")
async def delete_client(client_id: str, current_user: dict = Depends(get_current_user)):
    result = await db.clients.delete_one(
        {'id': client_id, 'user_id': current_user['id']}
    )
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail='Client not found')
    
    # Also delete related followup logs
    await db.followup_logs.delete_many({'client_id': client_id})
    
    return {'message': 'Client deleted successfully'}

@api_router.post("/clients/{client_id}/followup", response_model=FollowupResponse)
async def log_followup(
    client_id: str,
    followup_data: FollowupLog,
    current_user: dict = Depends(get_current_user)
):
    # Find client
    client = await db.clients.find_one(
        {'id': client_id, 'user_id': current_user['id']},
        {'_id': 0}
    )
    
    if not client:
        raise HTTPException(status_code=404, detail='Client not found')
    
    today = datetime.now(timezone.utc).date().isoformat()
    
    # Insert followup log
    log_doc = {
        'id': str(uuid.uuid4()),
        'client_id': client_id,
        'user_id': current_user['id'],
        'followup_date': today,
        'notes': followup_data.notes,
        'logged_at': datetime.now(timezone.utc).isoformat()
    }
    
    await db.followup_logs.insert_one(log_doc)
    
    # Calculate new next_followup_date
    cadence = client['followup_cadence']
    update_data = {
        'last_followup_date': today,
        'updated_at': datetime.now(timezone.utc).isoformat()
    }
    
    if cadence == 'specific_day':
        # One-time follow-up, mark as inactive
        update_data['is_active'] = False
        update_data['next_followup_date'] = None
        message = 'Follow-up logged · One-time follow-up completed'
    else:
        # Calculate next date
        next_date = calculate_next_followup_date(cadence)
        update_data['next_followup_date'] = next_date
        
        # Format message with next date
        from datetime import datetime as dt
        next_date_obj = dt.fromisoformat(next_date)
        formatted_date = next_date_obj.strftime('%B %d')
        message = f'Follow-up logged · Next follow-up: {formatted_date}'
    
    # Update client
    await db.clients.update_one(
        {'id': client_id},
        {'$set': update_data}
    )
    
    # Fetch updated client
    updated_client = await db.clients.find_one(
        {'id': client_id},
        {'_id': 0}
    )
    
    return FollowupResponse(
        client=ClientResponse(**updated_client),
        message=message
    )

# Include router
app.include_router(api_router)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=['*'],
    allow_headers=['*'],
)

# Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event('shutdown')
async def shutdown_db_client():
    client.close()
