from fastapi import APIRouter,Request
from config import *
from models.authentication import *
from utils.authentication import create_access_token,get_user_on_session_token,get_role_on_session_token

router = APIRouter(tags=['User'],prefix="/adminpanel")

@router.get("/user")
async def user(role:str,request: Request):

    user = await get_user_on_session_token(request)
    await get_role_on_session_token(role, request)
     
    user_list = []

    for us in db_adminpanel.find({"admin": {"$exists": False }}):
        user_list.append([us['id'], us['name']])

    return user_list