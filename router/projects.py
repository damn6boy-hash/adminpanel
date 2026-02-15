from fastapi import APIRouter,Request,HTTPException,Response, Query
import jwt
from config import *
from datetime import datetime,timedelta
from models.authentication import *
import hashlib
from utils.authentication import get_user_on_session_token
from utils.projects import *

router = APIRouter(tags=['Projects'],prefix="/adminpanel")

@router.get("/projects")
async def projects(request: Request, currency:str = None):
    user = await get_user_on_session_token(request)
    data = {
            "total": 0,
            "projects":[]
        }
    if 'admin' in user:
        search_user(data, currency)
    else:
        search_projects(data, user, currency)

    data['total'] = len(data['projects'])
    return data

@router.get("/projects/all")
async def all_projects(request: Request):
    user = await get_user_on_session_token(request)
    
    data = {
            "total": 0,
            "projects":[]
        }

    if 'admin' in user:
        user_not_admin = db_adminpanel.find({"admin": {"$exists": False }})
        for us in user_not_admin:
            get_all_projects(data, us)
    else:
        get_all_projects(data, user)
    
    data['total'] = len(data['projects'])

    return data

@router.get("/projects/{id}")
async def projects(id:str,request: Request):
    user = await get_user_on_session_token(request)

    if 'admin' in user:
        fields = {
            # Общие
            "id":id,
            "name": user['name'],
            "description": "Описание",
            "url": "Ссылка",
        
            # Экономика
            "commission": "",
            "transaction_fee": "",
            "indemnity": "",
            "limit": "",
        
            # Настройки
            "token": "",
            "webhook": "",
        
            # Выплаты
            "network": "TRX",
            "wallet": "Кошелёк",
            "withdrawal_threshold": "100$"
        }
        return fields

    pipeline_pr = [
                        { "$match": { "signature": id } },
                        { "$limit": 1 }
                    ]
    result = list(db_GBPaySubscription_merchant.aggregate(pipeline_pr))
    project = result[0] if result else None
    if not project:
        result = list(db_GBPaySubscription_merchant_eu.aggregate(pipeline_pr))
        project = result[0] if result else None
    if not project:
        result = list(db_GBPaySubscription_merchant_mir.aggregate(pipeline_pr))
        project = result[0] if result else None
 
    fields = {
    # Общие
    "id":id,
    "name": project['merchant'],
    "description": project['description'] if 'description' in project else "Описание",
    "url": project['url'] if 'url' in project else "Ссылка",

    # Экономика
    "commission": project['commission'],
    "transaction_fee": f"{project['eu_com'] if 'eu_com' in project else 0} EUR",
    "indemnity": project['refund'] if 'refund' in project else "",
    "limit": f"{project['limit'] if 'limit' in project else 0} Руб.",

    # Настройки
    "token": project['signature'],
    "webhook": project['callback'] if 'callback' in project else "",

    # Выплаты
    "network": "TRX",
    "wallet": "Кошелёк",
    "withdrawal_threshold": "-"
    }

    return fields