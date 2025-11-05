"""
Super simple MySQL demo for your 'hospital' database.
- Creates a 'patients' table if it doesn't exist
- Inserts a patient
- Reads patients
- Updates a row
- Deletes a row
Run:  python db_demo.py
"""

import mysql.connector
from mysql.connector import Error

# --- 1) Connection settings (edit if yours differ) ---
app.config['MYSQL_HOST'] = os.getenv('MYSQL_HOST', 'localhost')
app.config['MYSQL_USER'] = os.getenv('MYSQL_USER', 'root')
app.config['MYSQL_PASSWORD'] = os.getenv('MYSQL_PASSWORD')
app.config['MYSQL_DB'] = os.getenv('MYSQL_DB')
app.config['MYSQL_PORT'] = int(os.getenv('MYSQL_PORT', 3306))
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key')

def get_connection():
    """Open a new DB connection."""
    return mysql.connector.connect(**DB_CONFIG)

# --- 2) One-time setup: make a table we can play with ---
def create_patients_table():
    sql = """
    CREATE TABLE IF NOT EXISTS patients (
        id INT AUTO_INCREMENT PRIMARY KEY,
        first_name VARCHAR(50) NOT NULL,
        last_name  VARCHAR(50) NOT NULL,
        email      VARCHAR(100),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
            conn.commit()

# --- 3) CRUD helpers (Create / Read / Update / Delete) ---
def add_patient(first_name, last_name, email=None):
    sql = "INSERT INTO patients (first_name, last_name, email) VALUES (%s, %s, %s)"
    params = (first_name, last_name, email)
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            conn.commit()
            return cur.lastrowid  # new id

def get_patient(patient_id):
    sql = "SELECT id, first_name, last_name, email, created_at FROM patients WHERE id = %s"
    with get_connection() as conn:
        with conn.cursor(dictionary=True) as cur:
            cur.execute(sql, (patient_id,))
            return cur.fetchone()  # dict or None

def list_patients(limit=10):
    sql = "SELECT id, first_name, last_name, email, created_at FROM patients ORDER BY id DESC LIMIT %s"
    with get_connection() as conn:
        with conn.cursor(dictionary=True) as cur:
            cur.execute(sql, (limit,))
            return cur.fetchall()  # list[dict]

def update_patient_email(patient_id, new_email):
    sql = "UPDATE patients SET email = %s WHERE id = %s"
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, (new_email, patient_id))
            conn.commit()
            return cur.rowcount  # number of rows changed

def delete_patient(patient_id):
    sql = "DELETE FROM patients WHERE id = %s"
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, (patient_id,))
            conn.commit()
            return cur.rowcount

# --- 4) Quick demo flow ---
def main():
    try:
        print("Setting up table…")
        create_patients_table()

        print("Inserting sample patient…")
        new_id = add_patient("Ada", "Lovelace", "ada@example.com")
        print(f"  -> inserted id={new_id}")

        print("Reading it back…")
        print(get_patient(new_id))

        print("Listing latest patients…")
        for row in list_patients(limit=5):
            print(row)

        print("Updating email…")
        changed = update_patient_email(new_id, "ada.lovelace@hospital.test")
        print(f"  -> rows changed: {changed}")
        print(get_patient(new_id))

        print("Deleting the sample row…")
        deleted = delete_patient(new_id)
        print(f"  -> rows deleted: {deleted}")

    except Error as e:
        print("Error:", e)  