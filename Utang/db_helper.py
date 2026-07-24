# File: db_helper.py
import mysql.connector

def connect_db():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="", # Ilagay mo rito ang password ng MySQL mo kung meron
        database="utang_system"
    )