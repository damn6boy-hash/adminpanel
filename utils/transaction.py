from datetime import datetime, timedelta
from openpyxl import Workbook
from dateutil import parser
import csv
import os
from config import *

def get_commision(user):

    commision = {}
    pipeline = {}
    if user['project']:
        pipeline.update({"signature":{"$in":user['project']}})

    for project_db in db_GBPaySubscription_merchant.find(pipeline):
        commision[project_db['signature']] = {
                                                "commision":float(project_db['commission'] if 'commission' in project_db else 0), 
                                                "eu_com":float(project_db['eu_com'] if 'eu_com' in project_db else 0),
                                                "method":"СПБ"
                                            }

    for project_db_eu in db_GBPaySubscription_merchant_eu.find(pipeline):
        commision[project_db_eu['signature']] = {
                                                    "commision":float(project_db_eu['commission'] if 'commission' in project_db_eu else 0),
                                                    "eu_com":float(project_db_eu['eu_com'] if 'eu_com' in project_db_eu else 0), 
                                                    "method":"Visa/Mc"
                                                }

    for project_db_mir in db_GBPaySubscription_merchant_mir.find(pipeline):
        commision[project_db_mir['signature']] = {
                                                    "commision":float(project_db_mir['commission'] if 'commission' in project_db_mir else 0),
                                                    "eu_com":float(project_db_mir['eu_com'] if 'eu_com' in project_db_mir else 0),
                                                    "method":"МИР"
                                                }

    return commision

def get_filter(id = None, state = None, project = None, date_start = None, date_end = None, user = None):
    match_conditions = {}
    if user and 'project' in user:
        if project:
            if 'admin' in user:
                user_projects = db_adminpanel.find({"id":project})
                projects = []
                for us in user_projects:
                    for pr in us['project']:
                        projects.append(pr)
                match_conditions["user_id"] = {"$in": projects}
            else:
                match_conditions["user_id"] = project
        elif 'admin' not in user:     
            match_conditions["user_id"] = {"$in": user['project']}

    if id:
        match_conditions["order_id"] = id
    if state:
        match_conditions["status"] = state
   
    if date_start or date_end:
        date_filter = {}
        if date_start and date_end:
            dt =  datetime.fromisoformat(date_start)
            start_ts = int(datetime.combine(dt.date(), datetime.min.time()).timestamp())
            date_filter["$gte"] = start_ts
            dt =  datetime.fromisoformat(date_end)
            date_end_dt = int(datetime.combine(dt.date() + timedelta(days=1) - timedelta(seconds=1), datetime.min.time()).timestamp())
            date_filter["$lte"] = date_end_dt
        elif date_start:
            dt =  datetime.fromisoformat(date_start)
            start_ts = int(datetime.combine(dt.date(), datetime.min.time()).timestamp())
            date_filter["$gte"] = start_ts
        elif date_end:
            dt =  datetime.fromisoformat(date_end)
            date_end_dt = int(datetime.combine(dt.date() + timedelta(days=1) - timedelta(seconds=1), datetime.min.time()).timestamp()) 
            date_filter["$lte"] = date_end_dt
        match_conditions["datetime"] = date_filter

    return match_conditions