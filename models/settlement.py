from pydantic import BaseModel
from typing import Optional
from datetime import datetime
 
class Settlement_add(BaseModel):
    user_id:str
    amount: str  # или float, если нужна арифметика
    currency: str
    dateFrom: datetime  # или можно преобразовать в datetime
    dateTo: datetime
    additional_fee: str
    course: str
    hash: str
    fee: str  # или float, если планируется математика
    description: str
    paid_out:str
    paid_out_currency:str
    project:dict= {}

class Settlement_update(BaseModel):
    user_id:str = None
    amount: str = None
    currency: str = None
    dateFrom: datetime = None
    dateTo: datetime = None
    additional_fee: str = None
    course: str = None
    hash: str = None
    fee: str = None
    description: str = None
    paid_out: str = None
    paid_out_currency: str = None
    project: dict = None
    fee_amount: int = None
    income: int = None

class Calculation_get(BaseModel):
    user_id:str 
    date_start: datetime
    date_end: datetime
    currency:str
    currency_exchange:str