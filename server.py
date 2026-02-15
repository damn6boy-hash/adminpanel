
from fastapi.middleware.cors import CORSMiddleware
from pymongo.write_concern import WriteConcern
from fastapi import FastAPI,HTTPException
from datetime import datetime
from config import *
from pydantic import BaseModel
import uuid
import pytz
from router import authentication,projects,transactions,settlement,user
from starlette.staticfiles import StaticFiles

app = FastAPI()

app.include_router(authentication.router)
app.include_router(projects.router)
app.include_router(transactions.router)
app.include_router(settlement.router)
app.include_router(user.router)
app.add_middleware(
    CORSMiddleware,   
    allow_origins=["*"],
    allow_credentials=True,  
    allow_methods=["*"],
    allow_headers=["*"], 
    
)