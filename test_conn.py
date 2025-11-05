import os
from dotenv import load_dotenv
import mysql.connector

load_dotenv()

conn = mysql.connector.connect(
    host=os.getenv("MYSQL_HOST", "127.0.0.1"),
    port=int(os.getenv("MYSQL_PORT", "3306")),
    database=os.getenv("MYSQL_DB", "er"),
    user=os.getenv("MYSQL_USER"),
    password=os.getenv("MYSQL_PASSWORD"),
    auth_plugin="mysql_native_password",  # common on Windows installs
)

with conn.cursor() as cur:
    cur.execute("SELECT DATABASE();")
    print("Connected to DB:", cur.fetchone()[0])
    cur.execute("SHOW TABLES;")
    print("Tables:", [r[0] for r in cur.fetchall()])

conn.close()
