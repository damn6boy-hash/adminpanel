from pydantic import BaseModel
from typing import Optional
 
class Sigin(BaseModel):
    email:str
    password:str



 