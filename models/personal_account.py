from pydantic import BaseModel
from typing import Optional
 
class Patch_user(BaseModel):
    first_name:str
    last_name:str
    phone:str
    city:str
    state:str
    postcode:str
    country:str


class Patch_credentials(BaseModel):
    current_password:str
    email:str
    new_password:str