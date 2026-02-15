from fastapi import APIRouter,Request,HTTPException,Response
import jwt
from config import *
from datetime import datetime,timedelta,timezone
from models.authentication import *
import hashlib
import requests
from dateutil import parser
from utils.authentication import get_user_on_session_token
import pytz
from collections import defaultdict
from utils.transaction import *
from utils.other import *
from uuid import uuid4

router = APIRouter(tags=['Transactions'],prefix="/adminpanel")

@router.get("/transactions")
async def transactions(request: Request,id:str = None,state:str=None,project:str=None,date_start:str = None,date_end:str=None,page:int = 0,limit :int = 20):
    user = await get_user_on_session_token(request)

    transactions = []
    commision = get_commision(user)

    filter_stage = get_filter(id, state, project, date_start, date_end, user)

    pipeline = [
        {"$match": filter_stage},
        {"$sort": {"datetime": -1}},
        {"$skip": page * limit},
        {"$limit": limit}
    ]

    for doc in db_GBPaySubscription_order.aggregate(pipeline):
        if 'user_id' not in doc:
            continue
        if doc['datetime'] > 1748466240:
            dt_msk = datetime.utcfromtimestamp(doc["datetime"])
        else:
            dt_msk = datetime.utcfromtimestamp(doc["datetime"]) + timedelta(hours=3)
        com_doc = None
        if 'commision' in doc:
            if doc['commision'] != None and doc['commision'] != "":
                com_doc = doc['commision']
            else:
                com_doc = commision[doc['user_id']]['commision'] if doc['user_id'] in commision else 0
        else:
            com_doc = commision[doc['user_id']]['commision'] if doc['user_id'] in commision else 0
        transactions.append({
            "id": doc['order_id'],
            "amount": doc['amount'],
            "state": doc['status'],
            "date": dt_msk,
            "project_id": doc['user_id'],
            "project_name": doc['user'],
            "description": doc['description'],
            "commision": f"{com_doc}%",
            "method":commision[doc['user_id']]['method'],
            "margin": round( (doc['amount'] - commision[doc['user_id']]['eu_com'] if doc.get("currency", "RUB") != "RUB" else doc['amount'])*((100-float(commision[doc['user_id']]['commision']))/100),2) if doc['user_id'] in commision else 0,
            "payment_type": doc['payment_type'] if 'payment_type' in doc else ""
        })
    data = {
        "total":db_GBPaySubscription_order.count_documents(filter_stage),
        "transactions":transactions
    }

    return data


@router.get('/transactions/export')
async def transactions_export(request: Request,id:str = None,state:str=None,project:str=None,date_start:str = None,date_end:str=None, type: str = None):
    user = await get_user_on_session_token(request)

    commision = get_commision(user)

    transactions_list = [["order_id", "amount", "income", "status", "description", "datetime"]]
    
    filter_stage = get_filter(id, state, project, date_start, date_end, user)

    pipeline = [
        {"$match": filter_stage}
    ]

    for tr in db_GBPaySubscription_order.aggregate(pipeline):
        if 'user_id' not in tr:
            continue
        transactions_list.append([tr['order_id'], tr['amount'],
                                 round( (tr['amount'] - commision[tr['user_id']]['eu_com'] if tr.get("currency", "RUB") != "RUB" else tr['amount'])*((100-float(commision[tr['user_id']]['commision']))/100),2) if tr['user_id'] in commision else 0,
                                "Отклонено" if tr['status'] == "rejected" else tr['status'], tr['description'], datetime.utcfromtimestamp(tr['datetime'])])
    if type == "xls":
       file_name = f"Transactions_{uuid4( )}.xls"
       title = "Transactions"
       return await export_xls(file_name, title, transactions_list)
    elif type == "csv":
       file_name = f"Transactions_{uuid4( )}.csv"
       return await export_csv(file_name, transactions_list)

@router.get("/billing/info")
async def get_billing_info(request: Request):
    user = await get_user_on_session_token(request)
    commision = get_commision(user)
    pipeline_new = []

    if user['project']:
        pipeline_new.append({"$match": { "stage": 100, "user_id": {"$in": user['project']}}})
    if 'admin' in user:
        user_not_admin = db_adminpanel.find({"admin": {"$exists": False }})
        projects = []
        for us in user_not_admin:
            for pr in us['project']:
                projects.append(pr)
        print(projects)
        pipeline_new.append({"$match": { "stage": 100, "user_id":{"$in":projects}}})
    else:
        pipeline_new.append({"$match": { "stage": 100}})

    #pipeline_new.append({"$group": {"_id": {"currency": "$currency", "user_id":"$user_id"}, "total_amount": {"$sum": "$amount"}}})
    #pipeline_new.append({"$group": {"_id": "$_id.user_id", "currency": { "$first:": "$currency" }, "total_amount": {"$sum": "$amount"}}})

    print(pipeline_new)

    amount = 0
    available_to_withdraw = 0
    amount_usd = 0
    available_to_withdraw_usd = 0
    amount_eu = 0
    available_to_withdraw_eu = 0

    for doc in list(db_GBPaySubscription_order.aggregate(pipeline_new)):
        if doc['_id'] is None:
            continue
        currency = doc.get("currency", "RUB")
        if currency == "USD":
            amount_usd += doc.get("amount", 0)
            available_to_withdraw_usd += (doc.get("amount", 0)-float(commision[doc["user_id"]]['eu_com']))*((100-commision[doc["user_id"]]['commision'])/100)
        elif currency == "EUR":
            amount_eu += doc.get("amount", 0)
            available_to_withdraw_eu += (doc.get("amount", 0)-float(commision[doc["user_id"]]['eu_com']))*((100-commision[doc["user_id"]]['commision'])/100) 
        elif currency == "RUB":
            amount += doc.get("amount", 0)
            available_to_withdraw += doc.get("amount", 0)*((100-commision[doc["user_id"]]['commision'])/100)

    balances = [
        {
            "amount": f"{round(amount_usd,2):,}".replace(",", " "),
            "available_to_withdraw":f"{round(available_to_withdraw_usd,2):,} USD".replace(",", " "),
            "currency":"USD"
        },
        {
            "amount":f"{round(amount,2):,}".replace(",", " "),
            "available_to_withdraw":f"{round(available_to_withdraw,2):,} RUB".replace(",", " "),
            "currency":"RUB"
        },
        {
            "amount":f"{round(amount_eu,2):,}".replace(",", " "),
            "available_to_withdraw":f"{round(available_to_withdraw_eu,2):,} EUR".replace(",", " "),
            "currency":"EUR"
        }
    ]

    return {"balances":balances}

#актуальный запрос
@router.get("/analytics/charts_new")
async def get_analytics_charts(period:str,request: Request,date_start:str = None,date_end:str = None,currency:str = None,project:str = None):
    user = await get_user_on_session_token(request)

    date_end_dt = None

    if period == "interval" and (date_start or date_end):
        if date_end:
            dt_end =  datetime.fromisoformat(date_end)
            date_end_dt = int(datetime.combine(dt_end.date() + timedelta(days=1) - timedelta(seconds=1), datetime.min.time()).timestamp())            
        if date_start:
            dt_start =  datetime.fromisoformat(date_start)
            start_ts = int(datetime.combine(dt_start.date(), datetime.min.time()).timestamp())
               
    msk = pytz.timezone("Europe/Moscow")
    now_msk = datetime.now(msk)
    start_msk = None
    group_by = "hour"
    # Определяем начало периода
    if period == "day":
        start_msk = now_msk - timedelta(hours=24)
        group_by = "hour"
    elif period == "week":
        start_msk = now_msk - timedelta(days=7)
        group_by = "date"
    elif period == "month":
        start_msk = now_msk - timedelta(days=30)
        group_by = "date"
    elif period in ["interval", "allTime"]:
        start_msk = None
        group_by = "date"
        
        if period == "interval":
            try:
                ds = datetime.strptime(date_start, "%Y-%m-%dT%H:%M:%S.%f")
            except ValueError:
                ds = datetime.strptime(date_start, "%Y-%m-%dT%H:%M:%S")
    
            try:
                de = datetime.strptime(date_end, "%Y-%m-%dT%H:%M:%S")
            except ValueError:
                de = datetime.strptime(date_start, "%Y-%m-%dT%H:%M:%S.%f")
    
            if ds == de:
                group_by = "hour"

    # Перевод в UTC timestamps
    if start_msk:
        start_ts = start_msk.astimezone(pytz.utc).timestamp()
    if date_end_dt:
        now_ts = date_end_dt
    else:
        now_ts = now_msk.astimezone(pytz.utc).timestamp()+10800

    match_conditions = {"stage": 100}
    if user['project']:
        match_conditions["user_id"] = {"$in":user['project']}
    if project:
        if 'admin' in user:
            user_projects = db_adminpanel.find({"id":project})
            projects = []
            for us in user_projects:
                for pr in us['project']:
                    projects.append(pr)
            match_conditions["user_id"] = {"$in": projects}
        else:
            match_conditions["user_id"] = {"$in": [project]}

    if currency != "RUB":
        match_conditions["currency"] = currency
    else:
        match_conditions["currency"] = {"$exists": False }
    
    pipeline = []
    if period != "allTime":
        match_conditions["datetime"] = {"$gte": int(start_ts), "$lte": int(now_ts)}
        pipeline.append({"$sort": {"datetime": 1}})  

    if period == "allTime":
        pipeline.append({"$sort": {"datetime": -1}})
    
    pipeline.append({"$match": match_conditions})
    pipeline.append({'$project': {
        '_id': 0,
        'datetime': 1,
        'commission': 1,
        'user_id': 1,
        'amount': 1
    }}
    )
    commision = get_commision(user)

    charts = {"turnover":defaultdict(float),
              "transactions":defaultdict(float),
              "margin":defaultdict(float)}
    print(pipeline)
    docs = db_GBPaySubscription_order.aggregate(pipeline)
    for doc in docs:

        if 'user_id' not in doc:
            continue
        
        dt_msk = datetime.utcfromtimestamp(doc["datetime"])

        if group_by == "hour":
            if doc['datetime'] > 1748466240:
                dt_msk = datetime.utcfromtimestamp(doc["datetime"])
            else:
                dt_msk = datetime.utcfromtimestamp(doc["datetime"]) + timedelta(hours=3)
            label = dt_msk.strftime("%Y-%m-%d %H:00")
        elif group_by == "date":
            
            label = dt_msk.strftime("%Y-%m-%d")

        if 'commision' in doc:
            if doc['commision'] != None and doc['commision'] != "":
                com_doc = doc['commision']
            else:
                com_doc = commision[doc['user_id']]['commision'] if doc['user_id'] in commision else 0
        else:
            com_doc = commision[doc['user_id']]['commision'] if doc['user_id'] in commision else 0
  
        eu_com = commision[doc['user_id']]['eu_com'] if doc['user_id'] in commision else 0
        #if currency != "RUB":
        #    charts['turnover'][label] += float(doc.get("amount", 0))*((100-float(eu_com))/100)
        #else:
        charts['turnover'][label] += float(doc.get("amount", 0))

        if 'admin' in user:
            gateway_com = 6
            if 'gateway' in doc:
                gateway_com = 9 if doc['gateway'] == "UPAY" else gateway_com
            if currency != "RUB":
                charts['margin'][label] += (float(doc.get("amount", 0))-float(eu_com))*((float(com_doc))/100 - float(gateway_com)/100)
            else:
                charts['margin'][label] += float(doc.get("amount", 0))*((float(com_doc))/100 - float(gateway_com)/100)
        else:
            if currency != "RUB":
                charts['margin'][label] += (float(doc.get("amount", 0))-float(eu_com))*((100-float(com_doc))/100)
            else:
                charts['margin'][label] += float(doc.get("amount", 0))*((100-float(com_doc))/100)
        charts['transactions'][label] += 1

    # Сборка итогов — отсортированный список
    charts_value = {"turnover":{"title":"Оборот","points":[],"value":0},
                    "transactions":{"title":"Количество транзакций","points":[],"value":0},
                    "margin":{"title":"Прибыль","points":[],"value":0}}

    for label in charts['turnover'].keys():
       
        amount = float(charts['turnover'][label])
        charts_value['turnover']['value'] += amount
        charts_value['turnover']['points'].append({"label": label, "value": amount})

        charts_value['transactions']['value'] += charts['transactions'][label]
        charts_value['transactions']['points'].append({"label": label, "value": charts['transactions'][label]})

        amount = float(charts['margin'][label])
        charts_value['margin']['value'] +=  amount
        charts_value['margin']['points'].append({"label": label, "value": amount})
    charts_value['margin']['value'] = f"{round(charts_value['margin']['value'],2):,} {currency}".replace(",", " ")
    charts_value['turnover']['value'] = f"{round(charts_value['turnover']['value'],2):,} {currency} ".replace(",", " ")
    charts_value['transactions']['value'] = f"{int(charts_value['transactions']['value']):,}".replace(",", " ")

    if period == "allTime":
        for key in ['margin','turnover','transactions']:
            charts_value[key]['points']=charts_value[key]['points'][::-1]

    return {"charts":charts_value}

@router.get("/analytics/charts")
async def get_analytics_charts(type:str,period:str,request: Request,date_start:str = None,date_end:str = None,currency:str = None,project:str = None):
    user = await get_user_on_session_token(request)
    titel = ""
    date_end_dt = None
    if period == "interval":
    
        if date_start or date_end:
            if date_start and date_end:
                dt = datetime.strptime(date_start, "%Y-%m-%dT%H:%M:%S.%fZ")
                start_ts = int(datetime.combine(dt.date(), datetime.min.time()).timestamp())
                dt = datetime.strptime(date_end, "%Y-%m-%dT%H:%M:%S.%fZ")
                date_end_dt = int(datetime.combine(dt.date(), datetime.min.time()).timestamp())
               
            elif date_end:
    
                dt = datetime.strptime(date_end, "%Y-%m-%dT%H:%M:%S.%fZ")
                date_end_dt = int(datetime.combine(dt.date(), datetime.min.time()).timestamp())
              
            elif date_start:
                dt = datetime.strptime(date_start, "%Y-%m-%dT%H:%M:%S.%fZ")
                start_ts = int(datetime.combine(dt.date(), datetime.min.time()).timestamp())
               
    convert = get_valute(currency)

    msk = pytz.timezone("Europe/Moscow")
    now_msk = datetime.now(msk)
    start_msk = None
    group_by = "hour"
    # Определяем начало периода
    if period == "day":
        start_msk = now_msk - timedelta(hours=24)
        group_by = "hour"
    elif period == "week":
        start_msk = now_msk - timedelta(days=7)
        group_by = "date"
    elif period == "month":
        start_msk = now_msk - timedelta(days=30)
        group_by = "date"
    elif period == "allTime":
        start_msk = None
        group_by = "date"

    
    # Перевод в UTC timestamps
    if start_msk:
        start_ts = start_msk.astimezone(pytz.utc).timestamp()
    if date_end_dt:
        now_ts = date_end_dt
    else:
        now_ts = now_msk.astimezone(pytz.utc).timestamp()
    totals = defaultdict(float)
    pipeline = {
                    "stage": 100,
                    "user_id":{"$in":user['project']}
              }
    if project:
        pipeline['user_id']= {"$in":[project]}

    if project:
        if 'admin' in user:
            user_projects = db_adminpanel.find({"id":project})
            projects = []
            for us in user_projects:
                for pr in us['project']:
                    projects.append(pr)
            pipeline['user_id']= {"$in":projects}
        else:
            pipeline['user_id']= {"$in":[project]}

    if period != "allTime":
            pipeline.update({"datetime": {"$gte": start_ts, "$lte": now_ts}})
    if type == 'turnover':
        titel = "Оборот"

        docs  = db_GBPaySubscription_order.find(pipeline)
        for doc in docs:
            dt_utc = datetime.utcfromtimestamp(doc["datetime"]).replace(tzinfo=pytz.utc)
            dt_msk = dt_utc.astimezone(msk)

            if group_by == "hour":
                label = dt_msk.strftime("%Y-%m-%d %H:00")
            elif group_by == "date":
                label = dt_msk.strftime("%Y-%m-%d")
            
            totals[label] += doc.get("amount", 0)

    if type == 'transactions':
        titel = "Количество транзакций"
        docs  = db_GBPaySubscription_order.find(pipeline)
        for doc in docs:
            dt_utc = datetime.utcfromtimestamp(doc["datetime"]).replace(tzinfo=pytz.utc)
            dt_msk = dt_utc.astimezone(msk)

            if group_by == "hour":
                label = dt_msk.strftime("%Y-%m-%d %H:00")
            elif group_by == "date":
                label = dt_msk.strftime("%Y-%m-%d")
            
            totals[label] += 1

    if type == 'margin':
        commision = {}
        #for project in db_GBPaySubscription_merchant
        docs  = db_GBPaySubscription_order.find(pipeline)
    
        for doc in docs:
            dt_utc = datetime.utcfromtimestamp(doc["datetime"]).replace(tzinfo=pytz.utc)
            dt_msk = dt_utc.astimezone(msk)

            if group_by == "hour":
                label = dt_msk.strftime("%Y-%m-%d %H:00")
            elif group_by == "date":
                label = dt_msk.strftime("%Y-%m-%d")
            
            totals[label] += doc.get("amount", 0)*((100-commision)/100)

    # Сборка итогов — отсортированный список
    graph_data = []
    value = 0
    for label in sorted(totals.keys()):
        amount = round(float(totals[label])/float(convert), 2)
        value += amount
        graph_data.append({"label": label, "value": amount})

    
    return {"points":graph_data,"titel":titel,'value':round(value,2)}