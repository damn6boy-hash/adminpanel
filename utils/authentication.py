from fastapi import APIRouter,Request,HTTPException,Response
import jwt
from config import *
from datetime import datetime,timedelta
import hashlib

async def get_hash_password(password:str):
        hash_password = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), Authentication_config.SECRET_KEY.encode(),100000)
        return str(hash_password)

async def create_access_token(data: dict):
    data.update({"exp": datetime.now() + timedelta(hours=3600) })
    encoded_jwt = jwt.encode(data, Authentication_config.SECRET_KEY_AUTH, algorithm=Authentication_config.ALGORITHM)
    return encoded_jwt  

async def get_info_on_session_token(request: Request):
    try:
        
        if 'authorization' in request.headers:
            token = request.headers['authorization']
        else:
            if '__session' in request.cookies:
                token = request.cookies['access_token']
            else:
                if 'Authorization' in request.cookies:
                    token = request.cookies['Authorization']
                else:
                    return False
       # payload = Redis_session.get()
        payload = jwt.decode(str(token), Authentication_config.SECRET_KEY_AUTH, algorithms=[Authentication_config.ALGORITHM])
      
        return payload
    except:
        return False
async def get_user_on_session_token(request: Request):
    payload = await get_info_on_session_token(request)

    if not payload:
        raise  HTTPException(status_code=401,detail="The user is not logged in") 
    if 'email' not in payload:
        raise  HTTPException(status_code=401,detail="The user is not logged in")
    user = db_adminpanel.find_one({"email":payload['email']},{"password":0,"_id":0})
    if user:
        return user 
    raise  HTTPException(status_code=401,detail="The user is not logged in")

async def get_role_on_session_token(role:str, request: Request):
    user = await get_user_on_session_token(request)
    if 'admin' in user:
        role_db = "admin" if user['admin'] is True else "user"
    else:
        role_db = "user"

    if role_db == role:
          return True
    else:
          raise HTTPException(status_code=479,detail="Invalid role")
