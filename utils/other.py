import requests
from openpyxl import Workbook
from dateutil import parser
import csv
import os

def get_valute(currency):
    url = "https://www.cbr-xml-daily.ru/daily_json.js"
    response = requests.get(url)
    data_valute = response.json()

    usd = float(data_valute["Valute"]["USD"]["Value"])*1.02
    eur = float(data_valute["Valute"]["EUR"]["Value"])*1.02
    convert = 1
    if currency:
        if currency == 'EUR':
            convert = eur
        if currency == 'USD':
            convert = usd

    return convert

async def export_xls(file_name, title, data_list):
    wb = Workbook()
    sheet = wb.active
    sheet.title = title
    for row in data_list:
        sheet.append(row)

    static_dir = '/admin/static'
    os.makedirs(static_dir, exist_ok=True)  # создаст папку, если её нет

    file_path = os.path.join(static_dir, file_name)
    wb.save(file_path)
    download_url =  f"https://panel.grow-bank.io/static/{file_name}"
    return {"download_url": download_url}

async def export_csv(file_name, data_list):
    static_dir = '/admin/static'
    os.makedirs(static_dir, exist_ok=True)  # создаст папку, если её нет
    file_path = os.path.join(static_dir, file_name)

    with open(file_path, 'w', newline='') as f:
        csv.writer(f).writerows(data_list)

    download_url =  f"https://panel.grow-bank.io/static/{file_name}"
    return {"download_url": download_url}