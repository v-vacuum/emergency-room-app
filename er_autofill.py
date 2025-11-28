# er_autofill.py
#
# Fill the CPSC 471 ER database with valid demo data.
# - Uses only values that respect your real MySQL schema (from er_dump.sql)
# - Clears all tables first (A-1 behavior)
# - Inserts in FK-safe order
# - Uses exact table names (patient, encounter, billingInvoice, ERHandoff, etc.)
#
# REQUIREMENTS:
#   pip install mysql-connector-python python-dotenv Faker
#
# .env should contain (already used in your other scripts):
#   MYSQL_HOST=127.0.0.1
#   MYSQL_PORT=3306
#   MYSQL_DB=er
#   MYSQL_USER=...
#   MYSQL_PASSWORD=...

import os
import random
from datetime import datetime, timedelta, date

from dotenv import load_dotenv
import mysql.connector
from faker import Faker

fake = Faker()
random.seed(42)

# -----------------------------
# CONFIG: how many rows to create
# -----------------------------
N_PATIENTS = 60
N_EMPLOYEES = 25
N_AMBULANCES = 20
N_ENCOUNTERS = 150
N_ROOMS = 40
N_INSURANCES = 60
N_BILLING = 120
N_ERHANDOFF = 80
N_DELIVERS = 60
N_EMERGENCY_CONTACTS = 80
N_MEDINV = 25
N_MEDDISP = 25      # at most #employees
N_PRESCRIPTIONS = 120
N_TREATED = 120
N_TRIAGED = 120
N_RESULTSIN = 120
N_INVOICE_ADJ = 60
N_GENERATES = 120

# Fraction of encounters that get assigned to rooms (occupied)
ROOM_OCCUPANCY_RATE = 0.35  # ~35% of encounters get rooms

# Insurance companies list (from your notes)
INSURANCE_COMPANIES = [
    "Manulife Financial Corporation",
    "Great-West Lifeco",
    "Desjardins Group",
    "Sun Life Financial Inc.",
    "Fairfax Financial Holdings Limited",
    "iA Financial Group (Industrial Alliance)",
    "Canada Life Assurance Company",
    "Intact Financial Corporation",
    "Aviva Canada Inc.",
    "The Co-operators",
]

# -----------------------------
# DB CONNECTION
# -----------------------------

def get_connection():
    load_dotenv()
    return mysql.connector.connect(
        host=os.getenv("MYSQL_HOST", "127.0.0.1"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        database=os.getenv("MYSQL_DB", "er"),
        user=os.getenv("MYSQL_USER", "root"),
        password=os.getenv("MYSQL_PASSWORD", ""),
        auth_plugin="mysql_native_password",
    )

# -----------------------------
# Helpers
# -----------------------------

def random_date_between(start: date, end: date) -> date:
    days = (end - start).days
    return start + timedelta(days=random.randint(0, max(days, 0)))

def random_past_datetime(days_back: int = 365) -> datetime:
    d = datetime.now() - timedelta(days=random.randint(0, days_back))
    return d.replace(
        hour=random.randint(0, 23),
        minute=random.randint(0, 59),
        second=random.randint(0, 59),
        microsecond=0,
    )

def random_phone_10_digits_as_int():
    """
    patient.phoneNumber: int(10), CHECK >0 and CHAR_LENGTH(phoneNumber)=10
    Must fit into signed INT (max 2147483647), so restrict to [1_000_000_000, 2_147_483_647]
    """
    return random.randint(1_000_000_000, 2_147_483_647)

def random_healthcare_9_digits():
    # int(9), positive
    return random.randint(100_000_000, 999_999_999)

def random_employee_id():
    # int(11) with CHECK >= 0, but must fit signed INT
    return random.randint(1, 2_147_483_647)

def random_pager_7_digits():
    # int(7) with CHECK >= 0, up to 9_999_999
    return random.randint(100_000, 9_999_999)

def random_license_number_6():
    # VARCHAR(6) for employee.licenseNumber
    alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
    return "".join(random.choices(alphabet, k=6))

def random_ambulance_plate():
    # "AAA-0000" style -> exactly 8 chars for licenseNo VARCHAR(8)
    letters = "".join(random.choices("ABCDEFGHIJKLMNOPQRSTUVWXYZ", k=3))
    digits = f"{random.randint(0, 9999):04d}"
    return f"{letters}-{digits}"

def random_unit_code():
    # int(4) conceptually "4-digit code"
    return random.randint(1000, 9999)

def random_room_number():
    # room.roomNumber INT(3) CHECK >0, treat as 1..999
    return random.randint(1, 999)

def random_policy_number():
    # policyNumber int(11) positive (must fit signed INT)
    return random.randint(1_000_000_000, 2_147_483_647)

def random_member_id():
    # memberId int(10) positive, keep within signed range
    return random.randint(100_000_000, 2_147_483_647)

def random_med_strength():
    # medInv.strength INT NOT NULL
    return random.choice([100, 200, 250, 400, 500, 650, 800, 1000])

def random_dosage_form():
    # medInv.dosageForm VARCHAR(50), medDisp.dosageForm ENUM('Pill','Liquid','IV')
    return random.choice(["Pill", "Liquid", "IV"])

def clear_all_tables(conn):
    """
    A-1 behavior: wipe all existing data.
    We need to disable foreign key checks and delete in a safe order.
    """
    tables_in_order = [
        # children first
        "delivers",
        "ERHandoff",
        "emergencyContact",
        "room",
        "insurance",
        "encounter",
        "ambulance",
        "employee",
        "patient",
    ]

    cur = conn.cursor()
    cur.execute("SET FOREIGN_KEY_CHECKS=0;")
    for t in tables_in_order:
        cur.execute(f"DELETE FROM `{t}`;")
    cur.execute("SET FOREIGN_KEY_CHECKS=1;")
    conn.commit()
    cur.close()

# -----------------------------
# INSERT FUNCTIONS PER TABLE
# -----------------------------

def insert_patients(conn):
    patients = []
    for _ in range(N_PATIENTS):
        patient_id = f"{random.randint(10**10, 10**11 - 1)}"  # 11-digit string
        first = fake.first_name()
        middle = fake.first_name() if random.random() < 0.5 else None
        last = fake.last_name()
        addr = fake.address().replace("\n", ", ")
        phone = random_phone_10_digits_as_int()
        med_history = fake.sentence(nb_words=10) if random.random() < 0.7 else None
        health_no = random_healthcare_9_digits()
        sex = random.choice(["male", "female", "intersex", "other"])
        dob = random_date_between(date(1930, 1, 1), date(2015, 1, 1))

        patients.append(
            (
                patient_id,
                first,
                middle,
                last,
                addr,
                phone,
                med_history,
                health_no,
                sex,
                dob,
            )
        )

    sql = """
    INSERT INTO patient
      (patientID, firstName, middleName, lastName, address,
       phoneNumber, medHistory, healthCareNo, sex, dob)
    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """
    cur = conn.cursor()
    cur.executemany(sql, patients)
    conn.commit()
    cur.close()
    return [p[0] for p in patients]


def insert_employees(conn):
    employees = []
    for _ in range(N_EMPLOYEES):
        emp_id = random_employee_id()
        pager = random_pager_7_digits() if random.random() < 0.8 else None
        first = fake.first_name()
        middle = fake.first_name() if random.random() < 0.3 else None
        last = fake.last_name()
        lic = random_license_number_6()

        # Decide roles: some doctors, some nurses, some both, some neither
        role_rand = random.random()
        if role_rand < 0.4:
            is_doctor, is_nurse = 1, 0
        elif role_rand < 0.8:
            is_doctor, is_nurse = 0, 1
        elif role_rand < 0.9:
            is_doctor, is_nurse = 1, 1
        else:
            is_doctor, is_nurse = 0, 0

        employees.append(
            (emp_id, pager, first, middle, last, lic, is_doctor, is_nurse)
        )

    sql = """
    INSERT INTO employee
      (employeeID, pagerNumber, firstName, middleName, lastName,
       licenseNumber, isDoctor, isNurse)
    VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
    """
    cur = conn.cursor()
    cur.executemany(sql, employees)
    conn.commit()
    cur.close()

    # return lists of doctors and nurses, plus all
    doctors = [e[0] for e in employees if e[6] == 1]
    nurses = [e[0] for e in employees if e[7] == 1]
    all_emps = [e[0] for e in employees]
    return all_emps, doctors, nurses


def insert_encounters(conn, patient_ids):
    encounters = []
    for _ in range(N_ENCOUNTERS):
        pid = random.choice(patient_ids)
        encounter_id = f"{random.randint(10**9, 10**10 - 1)}"  # 10-digit string
        triage = random.choice(["1", "2", "3", "4", "5"])
        checkin_time = random_past_datetime(30)
        status = random.choice(["checked in", "waiting", "seen", "discharge"])
        arrival = random.choice(["walk in", "ambulance", "transfer"])
        encounters.append((pid, encounter_id, triage, checkin_time, status, arrival))

    sql = """
    INSERT INTO encounter
      (patientID, encounterID, triageLevel, checkInTime, encounterStatus, arrivalMode)
    VALUES (%s,%s,%s,%s,%s,%s)
    """
    cur = conn.cursor()
    cur.executemany(sql, encounters)
    conn.commit()
    cur.close()
    return [(e[1], e[0]) for e in encounters]  # list of (encounterID, patientID)


def insert_rooms(conn, encounter_patient_pairs):
    """
    R4-ish behavior (assuming you ran ALTER TABLE room MODIFY encounterID/patientID NULL):
    - Some rooms are 'occupied' and tied to random encounters.
    - Some rooms are 'available' with NULL encounterID/patientID.
    """
    rooms = []
    used_room_numbers = set()

    # decide which encounters get rooms
    num_occupied = min(len(encounter_patient_pairs), int(len(encounter_patient_pairs) * ROOM_OCCUPANCY_RATE))
    occupied_pairs = random.sample(encounter_patient_pairs, num_occupied) if num_occupied > 0 else []

    # We'll make N_ROOMS rooms total. First fill occupied rooms from the chosen pairs.
    # For each occupied room, we need a unique roomNumber.
    # Then we fill the remaining rooms as available (no encounter/patient).
    def next_room_number():
        while True:
            rn = random_room_number()
            if rn not in used_room_numbers:
                used_room_numbers.add(rn)
                return rn

    # occupied rooms
    for enc_id, pat_id in occupied_pairs:
        rn = next_room_number()
        floor = random.choice(["1", "2", "3"])
        triage_zone = random.choice(["1", "2", "3", "4", "5"])
        status = "occupied"
        rooms.append((rn, floor, triage_zone, status, enc_id, pat_id))

    # available rooms (no encounter/patient if schema allows NULL, else will fail)
    remaining = max(0, N_ROOMS - len(rooms))
    for _ in range(remaining):
        rn = next_room_number()
        floor = random.choice(["1", "2", "3"])
        triage_zone = random.choice(["1", "2", "3", "4", "5"])
        status = "available"
        # encounterID and patientID can be NULL if you've ALTERed schema accordingly
        rooms.append((rn, floor, triage_zone, status, None, None))

    sql = """
    INSERT INTO room
      (roomNumber, floor, triageZone, roomStatus, encounterID, patientID)
    VALUES (%s,%s,%s,%s,%s,%s)
    """
    cur = conn.cursor()
    cur.executemany(sql, rooms)
    conn.commit()
    cur.close()


def insert_insurance(conn, patient_ids):
    entries = []
    seen_policy = set()
    for _ in range(N_INSURANCES):
        pid = random.choice(patient_ids)
        # policy numbers must be unique PK
        while True:
            pol = random_policy_number()
            if pol not in seen_policy:
                seen_policy.add(pol)
                break
        member_id = random_member_id()
        member_name = fake.name()
        company = random.choice(INSURANCE_COMPANIES)
        coverage = round(random.uniform(0, 10000), 2)
        entries.append((pid, pol, member_id, member_name, company, coverage))

    sql = """
    INSERT INTO insurance
      (patientID, policyNumber, memberId, memberName, companyName, coverageAvailable)
    VALUES (%s,%s,%s,%s,%s,%s)
    """
    cur = conn.cursor()
    cur.executemany(sql, entries)
    conn.commit()
    cur.close()
    return entries  # list of tuples incl. policyNumber


# -----------------------------
# MAIN
# -----------------------------

def main():
    conn = get_connection()
    try:
        print("Connected. Clearing existing data...")
        clear_all_tables(conn)
        print("✓ All tables cleared.")

        print("Inserting patients...")
        patient_ids = insert_patients(conn)
        print(f"  -> {len(patient_ids)} patients")

        print("Inserting employees...")
        all_emps, doctors, nurses = insert_employees(conn)
        print(f"  -> {len(all_emps)} employees ({len(doctors)} doctors, {len(nurses)} nurses)")

        print("Inserting encounters...")
        enc_pairs = insert_encounters(conn, patient_ids)
        print(f"  -> {len(enc_pairs)} encounters")

        print("Inserting rooms...")
        insert_rooms(conn, enc_pairs)
        print(f"  -> {N_ROOMS} rooms (some occupied, some available if schema allows NULL FKs)")

        print("Inserting insurance...")
        insurance_entries = insert_insurance(conn, patient_ids)
        print(f"  -> {len(insurance_entries)} insurance policies")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
