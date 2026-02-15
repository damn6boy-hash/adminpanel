from pymongo import MongoClient
from pybit.unified_trading import HTTP
import redis 


client_bot = MongoClient("mongodb://localhost:27017")

db_GBPaySubscription_users = client_bot.GBPaySubscription.users
db_GBPaySubscription_channal = client_bot.GBPaySubscription.channal
db_GBPaySubscription_order = client_bot.GBPaySubscription.order
db_GBPaySubscription_merchant = client_bot.GBPaySubscription.merchant
db_GBPaySubscription_merchant_eu = client_bot.GBPaySubscription.merchant_eu
db_GBPaySubscription_merchant_mir = client_bot.GBPaySubscription.merchant_mir

db_adminpanel = client_bot.GBPaySubscription.adminpanel
db_settlement = client_bot.GBPaySubscription.settlement


