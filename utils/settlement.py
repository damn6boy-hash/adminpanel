from datetime import datetime, timedelta

def get_filter_settlement(id = None, project = None, user_id = None, date_start = None, date_end = None):

    match_conditions = {}

    if id:
        match_conditions["_id"] = id

    if project:
        #match_conditions[f"project.{project}"] = {"$exists" : 1}
        match_conditions["user_id"] = project

    if user_id:
        match_conditions["user_id"] = user_id

    #if date_start or date_end:
    #    date_filter = {}
    #    if date_start and date_end:
    #        dt =  datetime.fromisoformat(date_start)
    #        start_ts = int(datetime.combine(dt.date(), datetime.min.time()).timestamp())
    #        date_filter["$gte"] = start_ts
    #        dt =  datetime.fromisoformat(date_end)
    #        date_end_dt = int(datetime.combine(dt.date() + timedelta(days=1) - timedelta(seconds=1), datetime.min.time()).timestamp())
    #        date_filter["$lte"] = date_end_dt
    #    elif date_start:
    #        dt =  datetime.fromisoformat(date_start)
    #        start_ts = int(datetime.combine(dt.date(), datetime.min.time()).timestamp())
    #        date_filter["$gte"] = start_ts
    #    elif date_end:
    #        dt =  datetime.fromisoformat(date_end)
    #        date_end_dt = int(datetime.combine(dt.date() + timedelta(days=1) - timedelta(seconds=1), datetime.min.time()).timestamp()) 
    #        date_filter["$lte"] = date_end_dt
    #    match_conditions["datetime"] = date_filter

    return match_conditions