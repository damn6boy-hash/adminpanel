from config import *
from utils.other import *

def search_user(data, currency:str = None):
    user_not_admin = db_adminpanel.find({"admin": {"$exists": False }})

    for us in user_not_admin:
        turnover = 0
        margin = 0
        for pr in us['project']:
            pipeline_pr = [
                        { "$match": { "signature": pr } },
                        { "$limit": 1 }
                    ]
            result = list(db_GBPaySubscription_merchant.aggregate(pipeline_pr))
            project = result[0] if result else None
            method = "СПБ"
            if not project:
                result = list(db_GBPaySubscription_merchant_eu.aggregate(pipeline_pr))
                project = result[0] if result else None
                method = "Visa/Mc"
            if not project:
                result = list(db_GBPaySubscription_merchant_mir.aggregate(pipeline_pr))
                project = result[0] if result else None
                method = "МИР"
            if project:
                commission = project['commission'] if 'commission' in project else 0

                pipeline = [
                                {
                                    "$match": {
                                        "user_id": project['signature'],
                                        "stage": 100
                                    }
                                }
                            ]
                
                if currency != "RUB":
                    pipeline[0]["$match"]["currency"] = currency
                    eu_com = project['eu_com'] if 'eu_com' in project else 0
                else:
                    pipeline[0]["$match"]["currency"] = {"$exists": False }

                docs = list(db_GBPaySubscription_order.aggregate(pipeline))
                for doc in docs:
                    if currency != "RUB":
                        turnover += float(doc.get("amount", 0))*((100-float(eu_com))/100)
                        margin += float(doc.get("amount", 0))*((100-float(eu_com))/100)*((100-float(commission))/100)
                    else:
                        turnover += float(doc.get("amount", 0))
                        margin += float(doc.get("amount", 0))*((100-float(commission))/100)
        
        data['projects'].append({
                    "id":us['id'],
                    "name":us['name'],
                    "type":"СБП",
                    "description":"",
                    "URL":"",
                    "turnover": f"{round(turnover,2):,}".replace(",", " "),
                    "income": f"{round(margin,2):,}".replace(",", " "),
                    "method": f"{method} {commission}%",
                    "balance":100,
                    "status": "Активирован"
                    })

    return data

def search_projects(data, user, currency:str = None):
    for pr in user['project']:
        pipeline_pr = [
                        { "$match": { "signature": pr } },
                        { "$limit": 1 }
                    ]
        result = list(db_GBPaySubscription_merchant.aggregate(pipeline_pr))
        project = result[0] if result else None
        method = "СПБ"
        if not project:
            result = list(db_GBPaySubscription_merchant_eu.aggregate(pipeline_pr))
            project = result[0] if result else None
            method = "Visa/Mc"
        if not project:
            result = list(db_GBPaySubscription_merchant_mir.aggregate(pipeline_pr))
            project = result[0] if result else None
            method = "МИР"
        if project:   
            append_projects(data, project, method, currency)
    
    return data

def append_projects(data, project, method, currency:str = None):

    turnover = 0
    margin = 0
    commission = project['commission'] if 'commission' in project else 0

    convert = get_valute(currency)

    
    pipeline = [
                    {
                        "$match": {
                            "user_id": project['signature'],
                            "stage": 100
                        }
                    }
                ]
    if currency != "RUB":
        pipeline[0]["$match"]["currency"] = currency
        eu_com = project['eu_com'] if 'eu_com' in project else 0
    else:
        pipeline[0]["$match"]["currency"] = {"$exists": False }

    docs = list(db_GBPaySubscription_order.aggregate(pipeline))
    for doc in docs:
        if currency != "RUB":
            turnover += float(doc.get("amount", 0))-float(eu_com)
            margin += (float(doc.get("amount", 0))-float(eu_com))*((100-float(commission))/100)
        else:
            turnover += float(doc.get("amount", 0))
            margin += float(doc.get("amount", 0))*((100-float(commission))/100)
    settlement_amount = 0
    for doc in db_settlement.find({f"project.{project['signature']}":{"$exists":True}}):
        settlement_amount += float(doc['project'][project['signature']]['amount'])
    settlement_amount = round(margin - settlement_amount,2)
    data['projects'].append({
                    "id":project['signature'],
                    "name":project['merchant'],
                    "type":"СБП",
                    "description":"",
                    "URL":"",
                    "turnover": f"{round(turnover,2):,}".replace(",", " "),
                    "income": f"{round(margin,2):,}".replace(",", " "),
                    "method": f"{method} {commission}%",
                    "balance":f"{round(settlement_amount/float(convert),2):,}".replace(",", " "),
                    "status": "Активирован"
                    })

    return data


def get_all_projects(data, user):

    for pr in user['project']:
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
                data['projects'].append({
                        "id":project['signature'],
                        "name":project['merchant']
                        })

    return project