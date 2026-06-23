import pyodbc
import os
from dotenv import load_dotenv
load_dotenv()


def get_all_pharmacies():
    sql_config = (
    f"Driver={{{os.getenv('SQL_DRIVER')}}};"
    f"Server={os.getenv('SQL_SERVER')};"
    f"Database={os.getenv('SQL_DATABASE')};"
    f"Trusted_Connection={os.getenv('SQL_TRUSTED')};"
    )
    conn = pyodbc.connect(sql_config)
    cursor = conn.cursor()
    
    cursor.execute("SELECT id, name, address FROM Pharmacies")
    rows = cursor.fetchall()
    
    cursor.close()
    conn.close()
    return rows