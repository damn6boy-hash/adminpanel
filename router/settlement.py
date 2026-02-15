from fastapi import APIRouter,Request,HTTPException,Response
import jwt
from config import *
from datetime import datetime,timedelta
from models.settlement import *
from config import db_settlement
import hashlib
import uuid
from utils.authentication import get_user_on_session_token, get_role_on_session_token
from utils.other import *
from utils.settlement import *
from uuid import uuid4

router = APIRouter(tags=['Settlement'],prefix="/adminpanel")

@router.post("/settlement/add")
async def settlement_add(role:str,data:Settlement_add, request: Request):
    await get_role_on_session_token(role, request)
    settlement = dict(data)
    round_value = 2
    if data.currency == "RUB":
        round_value = 0

    dt = datetime.fromisoformat(str(settlement['dateFrom']))
    date_start = int(datetime.combine(dt.date(), datetime.min.time()).timestamp())
    de = datetime.fromisoformat(str(settlement['dateTo']))
    date_end = int(datetime.combine(de.date(), datetime.min.time()).timestamp()) 
    settlement.update({"dateFrom": date_start})
    settlement.update({"dateTo": date_end})  
    settlement.update({"fee_amount":round(float( 0 if data.amount == '' else data.amount)*(float(0 if data.fee == 0 else data.fee))/100,round_value)})
    settlement.update({"income":round(float(0 if data.amount == '' else data.amount)-settlement['fee_amount'],round_value)})
    settlement.update({"_id":str(uuid.uuid4())})
    print(settlement)
    db_settlement.insert_one(settlement)
    return settlement

@router.put("/settlement/update")
async def update_record(id: str, update_data: Settlement_update):

    update_dict = {k: v for k, v in update_data.dict().items() if v is not None}

    if not update_dict:
        raise HTTPException(status_code=400, detail="Нет данных для обновления")
    
    result = db_settlement.update_one(
        {"_id": id},
        {"$set": update_dict}
    )

    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Запись не найдена")
    
    return {"message": "Запись успешно обновлена"}

@router.get("/settlement/get")
async def settlement_get(request: Request, id:str = None, project:str=None, user_id:str = None, date_start:str = None,date_end:str=None,page:int = 0,limit :int = 20 ):
    user = await get_user_on_session_token(request)
    filter_stage = {"user_id":user['id']}
    if 'admin' in user:
        if user['admin']:
            filter_stage = {}

    pipeline = [
        {"$match": filter_stage},
        {"$sort": {"datetime": -1}},
        {"$skip": page * limit},
        {"$limit": limit}
    ]

    settlement_list = []
    for doc in db_settlement.aggregate(pipeline):
        settlement_list.append({
            "id":doc['_id'],
            "amount":doc['amount'],
            "currency":doc['currency'],
            "fee":doc['fee'],
            "fee_amount":doc['fee_amount'],
            "income":doc['income'],
            "dateFrom":datetime.utcfromtimestamp(doc['dateFrom']) if isinstance(doc['dateFrom'], int) else doc['dateFrom'],
            "dateTo":datetime.utcfromtimestamp(doc['dateTo']) if isinstance(doc['dateTo'], int) else doc['dateTo'],
            "hash":doc['hash'],
            "description":doc['description'],
            "course":doc['course'],
            "paid_out":doc['paid_out'],
            "paid_out_currency":doc['paid_out_currency'],
            "user_id": doc['user_id'],
            "additional_fee": doc['additional_fee']
        })
    return settlement_list

@router.delete("/settlement/delete")
async def settlement_delete(id:str, role:str,request: Request):
    user = await get_user_on_session_token(request)
    await get_role_on_session_token(role, request)
    if db_settlement.delete_one({"_id": id}):
        return {"Successful"}
    else:
        raise HTTPException(status_code=479, detail="Error")

@router.get("/settlement/export")
async def settlement_export(type: str, role:str,request: Request, id:str = None, project:str=None, user_id:str = None, date_start:str = None,date_end:str=None):
    user = await get_user_on_session_token(request)
    await get_role_on_session_token(role, request)
   
    filter_stage = get_filter_settlement(id, project, user_id, date_start, date_end)
    
    pipeline = [{"$match": filter_stage}]

    settlement_list = []
    for doc in db_settlement.aggregate(pipeline):
        if 'user_id' not in doc:
            continue
        settlement_list.append([doc['user_id'], doc['amount'], doc['currency'], datetime.utcfromtimestamp(doc['dateFrom']), 
                                datetime.utcfromtimestamp(doc['dateTo']), doc['additional_fee'], doc['course'], doc['hash'], 
                                doc['fee'], doc['description'], doc['paid_out'], doc['paid_out_currency'], doc['fee_amount'], doc['income']])

    if type == "xls":
       file_name = f"Settlement_{uuid4( )}.xls"
       title = "Settlement"
       return await export_xls(file_name, title, settlement_list)
    elif type == "csv":
       file_name = f"Settlement_{uuid4( )}.csv"
       return await export_csv(file_name, settlement_list)

@router.post("/settlement/get_calculation")
async def get_calculation( data:Calculation_get ,request: Request ):
    #user = await get_user_on_session_token(request)
    settlement = dict(data)
    all_turnover = 0
    all_margin = 0
    date_filter = {}
    data = {
            "info_projects":[]
           }
    convert = get_valute(settlement['currency'])
    user_db = db_adminpanel.find_one({"id": settlement['user_id']})

    if settlement['date_start'] or settlement['date_end']:
        date_filter = {}
        if settlement['date_start']:
            settlement['date_start'] = datetime.strptime(str(settlement['date_start']), "%Y-%m-%d %H:%M:%S%z") + timedelta(hours=3)
            dt =  datetime.fromisoformat(str(settlement['date_start']))
            start_ts = int(datetime.combine(dt.date(), datetime.min.time()).timestamp())
            date_filter["$gte"] = start_ts
        if settlement['date_end']:
            settlement['date_end'] = datetime.strptime(str(settlement['date_end']), "%Y-%m-%d %H:%M:%S%z") + timedelta(hours=3)
            dt =  datetime.fromisoformat(str(settlement['date_end']))
            date_end_dt = int(datetime.combine(dt.date() + timedelta(days=1) - timedelta(seconds=1), datetime.min.time()).timestamp()) 
            date_filter["$lte"] = date_end_dt
    
    for pr in user_db['project']:
        pipeline_pr = [
                        { "$match": { "signature": pr } },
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
        if project:   
            
            commission = project['commission'] if 'commission' in project else 0

            pipeline_tr = [
                                {
                                    "$match": {
                                        "user_id": project['signature'],
                                        "stage": 100
                                    }
                                }
                            ]
            
            turnover = 0 
            margin = 0
            if date_filter:
                pipeline_tr[0]["$match"]["datetime"] = date_filter

            docs = list(db_GBPaySubscription_order.aggregate(pipeline_tr))
            for doc in docs:
                turnover += float(doc.get("amount", 0))
                margin += float(doc.get("amount", 0))*((100-float(commission))/100)

            all_turnover += turnover
            all_margin += margin
            commission_value = all_turnover - all_margin
            #commission = 0
            #pipeline = [
            #                {
            #                    "$match": {
            #                        f"project.{project['signature']}": {"$exists": True}
            #                    }
            #                }
            #            ]
            #
            #for doc in db_settlement.aggregate(pipeline):
            #    settlement_amount += doc['project'][project['signature']]['amount']
            #
            ##settlement_amount = round(margin - settlement_amount,2)

            data['info_projects'].append({
                    "id":project['signature'],
                    "name":project['merchant'],
                    "turnover": f"{round(turnover/float(convert),2):,}".replace(",", " "),
                    "income": f"{round(margin/float(convert),2):,}".replace(",", " "),
                    "method": f"{commission}"
                    })
        
        data['all_turnover'] = f"{round(all_turnover/float(convert),2):,}".replace(",", " ")
        data['all_margin'] = f"{round(all_margin/float(convert),2):,}".replace(",", " ")
        data['commission_value'] = f"{round(commission_value/float(convert),2):,}".replace(",", " ")
    print(all_margin)
    data['payout'] = int(round(all_margin,2)/float(settlement['currency_exchange']))
    data['payout'] = f"{data['payout']:,}".replace(",", " ")
    return data