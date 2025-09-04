# backend/test_conn.py
import pyodbc
from app import db as dbmod

print("CONN_STR used:", dbmod.CONN_STR)
try:
    conn = dbmod.get_conn()
    cur = conn.cursor()
    cur.execute("SELECT TOP (1) * FROM dbo.vCurrentReferenceValues")
    print("Row:", cur.fetchone())
    conn.close()
    print("Connexion OK")
except Exception as e:
    print("Erreur:", e)
