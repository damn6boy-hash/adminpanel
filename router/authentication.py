from fastapi import APIRouter,Request,HTTPException,Response
import jwt
from config import *
from datetime import datetime,timedelta
from models.authentication import *
from config import db_adminpanel
import hashlib
from utils.authentication import create_access_token,get_user_on_session_token,get_role_on_session_token
router = APIRouter(tags=['Authentication'],prefix="/adminpanel")

# User Signin
@router.post("/authentication/signin")
async def sigin(user:Sigin,response: Response):
    

        user_db = db_adminpanel.find_one({"email":user.email.lower(),"password":user.password},{"password":0})
     
        if not user_db:
            raise HTTPException(status_code=479,detail="Invalid email or password")
        
        role = "admin" if 'admin' in user_db else "user"

        token = await create_access_token({"email":user_db['email']})
        response.set_cookie(key="Authorization",value=token)
        response.status_code = 200 
        return {"access_token":token,
                "role": role}

@router.post("/me")
async def sigin(request: Request):
        user = await get_user_on_session_token(request)
        del user['project']
        return user

@router.post("/role")
async def check_role(request: Request):
        user = await get_user_on_session_token(request)
        if 'admin' in user:
            role = "admin" if user['admin'] is True else "user"
        else:
            role = "user"
    
        return {"role": role}