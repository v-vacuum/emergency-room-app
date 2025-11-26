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
        "prescribedByDoc",
        "resultsIn",
        "treatedByDoc",
        "triagedByNurse",
        "medDisp",
        "medInv",
        "invoiceAdjustment",
        "generates",
        "billingInvoice",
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


def insert_ambulances(conn):
    entries = []
    seen_plates = set()
    for _ in range(N_AMBULANCES):
        # ensure unique plate
        while True:
            plate = random_ambulance_plate()
            if plate not in seen_plates:
                seen_plates.add(plate)
                break
        paramedic = fake.name()
        status = random.choice(["occupied", "maintenance", "outOfService"])
        unit = random_unit_code()
        entries.append((plate, paramedic, status, unit))

    sql = """
    INSERT INTO ambulance
      (licenseNo, paramedicName, ambulanceStatus, unitCode)
    VALUES (%s,%s,%s,%s)
    """
    cur = conn.cursor()
    cur.executemany(sql, entries)
    conn.commit()
    cur.close()
    return entries  # list of (licenseNo, paramedicName, ...)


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


def insert_billing_invoices(conn, encounter_patient_pairs, insurance_entries):
    """
    Billing invoices tie encounterID + patientID + policyNumber.
    We'll assign invoices only where patient has insurance.
    """
    # build map: patientID -> list of policyNumbers
    pol_by_patient = {}
    for pid, pol, member_id, member_name, company, cov in insurance_entries:
        pol_by_patient.setdefault(pid, []).append(pol)

    invoices = []
    # restrict to encounters whose patient has insurance
    eligible = [(enc_id, pat_id) for (enc_id, pat_id) in encounter_patient_pairs if pat_id in pol_by_patient]
    random.shuffle(eligible)
    to_use = eligible[:N_BILLING] if len(eligible) > N_BILLING else eligible

    for enc_id, pat_id in to_use:
        policy_num = random.choice(pol_by_patient[pat_id])
        inv_date = random_date_between(date(2022, 1, 1), date(2025, 1, 1))
        subtotal = round(random.uniform(0, 5000), 2)
        status = random.choice(["draft", "final", "paid"])
        invoices.append((enc_id, pat_id, policy_num, inv_date, subtotal, status))

    sql = """
    INSERT INTO billingInvoice
      (encounterID, patientID, policyNumber, invoiceDate, subTotal, billingStatus)
    VALUES (%s,%s,%s,%s,%s,%s)
    """
    cur = conn.cursor()
    cur.executemany(sql, invoices)
    conn.commit()

    # fetch the assigned invoiceIDs with encounter/patient/policy
    cur.execute("SELECT invoiceID, encounterID, patientID, policyNumber FROM billingInvoice;")
    invoice_rows = cur.fetchall()
    cur.close()
    # build index for convenience
    return invoice_rows  # list of (invoiceID, encID, patID, polNum)


def insert_generates(conn, invoice_rows):
    """
    generates: links policyNumber, patientID, invoiceID, encounterID
    We'll create up to N_GENERATES entries from available invoices.
    """
    entries = []
    random.shuffle(invoice_rows)
    to_use = invoice_rows[:N_GENERATES] if len(invoice_rows) > N_GENERATES else invoice_rows
    for inv_id, enc_id, pat_id, pol in to_use:
        entries.append((pol, pat_id, inv_id, enc_id))

    if not entries:
        return

    sql = """
    INSERT INTO generates
      (policyNumber, patientID, invoiceID, encounterID)
    VALUES (%s,%s,%s,%s)
    """
    cur = conn.cursor()
    cur.executemany(sql, entries)
    conn.commit()
    cur.close()


def insert_invoice_adjustments(conn, invoice_rows):
    entries = []
    # Only create a subset
    random.shuffle(invoice_rows)
    to_use = invoice_rows[:N_INVOICE_ADJ] if len(invoice_rows) > N_INVOICE_ADJ else invoice_rows
    for inv_id, enc_id, pat_id, pol in to_use:
        coverage = round(random.uniform(0, 2000), 2)
        entries.append((enc_id, pol, pat_id, inv_id, coverage))

    if not entries:
        return

    sql = """
    INSERT INTO invoiceAdjustment
      (encounterID, policyNumber, patientID, invoiceID, coverageProvided)
    VALUES (%s,%s,%s,%s,%s)
    """
    cur = conn.cursor()
    cur.executemany(sql, entries)
    conn.commit()
    cur.close()


def insert_emergency_contacts(conn, patient_ids):
    entries = []
    for _ in range(N_EMERGENCY_CONTACTS):
        pid = random.choice(patient_ids)
        name = fake.name()
        phone = random_phone_10_digits_as_int()
        entries.append((pid, name, phone))

    sql = """
    INSERT INTO emergencyContact
      (patientID, contactName, contactPhoneNo)
    VALUES (%s,%s,%s)
    """
    cur = conn.cursor()
    cur.executemany(sql, entries)
    conn.commit()
    cur.close()


def insert_erhandoff(conn, ambulances):
    entries = []
    for _ in range(N_ERHANDOFF):
        plate, paramedic, status, unit = random.choice(ambulances)
        handoff_time = random_past_datetime(30)
        notes = fake.sentence(nb_words=12) if random.random() < 0.7 else None
        entries.append((plate, paramedic, handoff_time, notes))

    sql = """
    INSERT INTO ERHandoff
      (licenseNo, paramedicName, handOffTime, notes)
    VALUES (%s,%s,%s,%s)
    """
    cur = conn.cursor()
    cur.executemany(sql, entries)
    conn.commit()

    # fetch actual handOffID values
    cur.execute("SELECT handOffID, licenseNo, paramedicName FROM ERHandoff;")
    rows = cur.fetchall()
    cur.close()
    return rows  # list of (handOffID, licenseNo, paramedicName)


def insert_delivers(conn, ambulances, encounter_patient_pairs):
    if not ambulances or not encounter_patient_pairs:
        return
    entries = []
    for _ in range(N_DELIVERS):
        plate, paramedic, status, unit = random.choice(ambulances)
        enc_id, pat_id = random.choice(encounter_patient_pairs)
        entries.append((plate, paramedic, enc_id, pat_id))

    sql = """
    INSERT INTO delivers
      (licenseNo, paramedicName, encounterID, patientID)
    VALUES (%s,%s,%s,%s)
    """
    cur = conn.cursor()
    cur.executemany(sql, entries)
    conn.commit()
    cur.close()


def insert_results_in(conn, erhandoff_rows, encounter_patient_pairs):
    if not erhandoff_rows or not encounter_patient_pairs:
        return
    entries = []
    for _ in range(N_RESULTSIN):
        handoff = random.choice(erhandoff_rows)
        handoff_id_int = handoff[0]
        # resultsIn.handOffID is VARCHAR(20) referencing ERHandoff.handOffID (INT)
        handoff_id_str = str(handoff_id_int)
        enc_id, pat_id = random.choice(encounter_patient_pairs)
        entries.append((handoff_id_str, enc_id, pat_id))

    sql = """
    INSERT INTO resultsIn
      (handOffID, encounterID, patientID)
    VALUES (%s,%s,%s)
    """
    cur = conn.cursor()
    cur.executemany(sql, entries)
    conn.commit()
    cur.close()


def insert_med_inv(conn):
    """
    Create a small catalog of meds.
    """
    base_meds = [
        "Amoxicillin",
        "Ibuprofen",
        "Acetaminophen",
        "Metformin",
        "Lisinopril",
        "Atorvastatin",
        "Omeprazole",
        "Azithromycin",
        "Hydromorphone",
        "Morphine",
    ]
    entries = []
    seen_keys = set()
    while len(entries) < N_MEDINV:
        name = random.choice(base_meds)
        strength = random_med_strength()
        form = random_dosage_form()  # we will keep dosageForm = 'Pill'/'Liquid'/'IV' too
        key = (name, strength, form)
        if key in seen_keys:
            continue
        seen_keys.add(key)
        cost = round(random.uniform(0, 500), 2)
        expiry = random_date_between(date(2025, 1, 1), date(2028, 12, 31))
        amount = random.randint(0, 500)
        entries.append((name, strength, form, cost, expiry, amount))

    sql = """
    INSERT INTO medInv
      (medName, strength, dosageForm, cost, expiry, amount)
    VALUES (%s,%s,%s,%s,%s,%s)
    """
    cur = conn.cursor()
    cur.executemany(sql, entries)
    conn.commit()
    cur.close()
    return entries  # list of (medName, strength, dosageForm, ...)


def insert_med_disp(conn, med_inv_entries, all_employees):
    if not med_inv_entries or not all_employees:
        return []
    # We'll link a subset of employees as having dispensed meds
    chosen_emps = random.sample(all_employees, min(N_MEDDISP, len(all_employees)))
    entries = []
    for emp_id in chosen_emps:
        medName, strength, dosageForm, cost, expiry, amount = random.choice(med_inv_entries)
        admin_method = "Not specified"
        disp_time = random_past_datetime(10)
        entries.append((emp_id, admin_method, disp_time, medName, strength, dosageForm))

    sql = """
    INSERT INTO medDisp
      (dispByEmployeeID, adminMethod, dispTime, medName, strength, dosageForm)
    VALUES (%s,%s,%s,%s,%s,%s)
    """
    cur = conn.cursor()
    cur.executemany(sql, entries)
    conn.commit()
    cur.close()
    return entries  # (dispByEmployeeID, adminMethod, dispTime, medName, strength, dosageForm)


def insert_prescribed_by_doc(conn, med_inv_entries, med_disp_entries, doctors, patient_ids):
    if not med_inv_entries or not doctors or not patient_ids:
        return

    # build a quick map from dispByEmployeeID -> (medName,strength,dosageForm) for linking
    disp_map = {}
    for dispByEmpID, adminMethod, dispTime, medName, strength, dosageForm in med_disp_entries:
        disp_map.setdefault(dispByEmpID, []).append((medName, strength, dosageForm))

    entries = []
    for _ in range(N_PRESCRIPTIONS):
        pat_id = random.choice(patient_ids)
        doc_id = random.choice(doctors)
        # choose a med from inventory
        medName, strength_int, dosageForm = random.choice(med_inv_entries)[:3]
        # prescribedByDoc.strength is VARCHAR(20) in your dump, so we store string
        strength_str = str(strength_int)

        # optionally tie to a matching medDisp entry if that doc has dispensed this med
        disp_id = None
        if doc_id in disp_map:
            disp_id = doc_id  # since medDisp PK is dispByEmployeeID
        else:
            # maybe no medDisp row for this doc, that's allowed
            disp_id = None

        entries.append((pat_id, doc_id, disp_id, medName, strength_str, dosageForm))

    sql = """
    INSERT INTO prescribedByDoc
      (patientID, employeeID, dispByEmployeeID, medName, strength, dosageForm)
    VALUES (%s,%s,%s,%s,%s,%s)
    """
    cur = conn.cursor()
    cur.executemany(sql, entries)
    conn.commit()
    cur.close()


def insert_treated_by_doc(conn, doctors, patient_ids):
    if not doctors or not patient_ids:
        return
    entries = []
    for _ in range(N_TREATED):
        pid = random.choice(patient_ids)
        doc = random.choice(doctors)
        entries.append((pid, doc))

    sql = """
    INSERT INTO treatedByDoc
      (patientID, employeeID)
    VALUES (%s,%s)
    """
    cur = conn.cursor()
    cur.executemany(sql, entries)
    conn.commit()
    cur.close()


def insert_triaged_by_nurse(conn, nurses, patient_ids):
    if not nurses or not patient_ids:
        return
    entries = []
    for _ in range(N_TRIAGED):
        pid = random.choice(patient_ids)
        nurse = random.choice(nurses)
        entries.append((pid, nurse))

    sql = """
    INSERT INTO triagedByNurse
      (patientID, employeeID)
    VALUES (%s,%s)
    """
    cur = conn.cursor()
    cur.executemany(sql, entries)
    conn.commit()
    cur.close()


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

        print("Inserting ambulances...")
        ambulances = insert_ambulances(conn)
        print(f"  -> {len(ambulances)} ambulances")

        print("Inserting encounters...")
        enc_pairs = insert_encounters(conn, patient_ids)
        print(f"  -> {len(enc_pairs)} encounters")

        print("Inserting rooms...")
        insert_rooms(conn, enc_pairs)
        print(f"  -> {N_ROOMS} rooms (some occupied, some available if schema allows NULL FKs)")

        print("Inserting insurance...")
        insurance_entries = insert_insurance(conn, patient_ids)
        print(f"  -> {len(insurance_entries)} insurance policies")

        print("Inserting billing invoices...")
        invoice_rows = insert_billing_invoices(conn, enc_pairs, insurance_entries)
        print(f"  -> {len(invoice_rows)} billingInvoice rows")

        print("Inserting generates (policy ↔ invoice)...")
        insert_generates(conn, invoice_rows)
        print("  -> generates inserted")

        print("Inserting invoice adjustments...")
        insert_invoice_adjustments(conn, invoice_rows)
        print("  -> invoiceAdjustment inserted")

        print("Inserting emergency contacts...")
        insert_emergency_contacts(conn, patient_ids)
        print("  -> emergencyContact inserted")

        print("Inserting ER handoffs...")
        erhandoff_rows = insert_erhandoff(conn, ambulances)
        print(f"  -> {len(erhandoff_rows)} ERHandoff rows")

        print("Inserting delivers (ambulance → encounter/patient)...")
        insert_delivers(conn, ambulances, enc_pairs)
        print("  -> delivers inserted")

        print("Inserting resultsIn (handoff → encounter/patient)...")
        insert_results_in(conn, erhandoff_rows, enc_pairs)
        print("  -> resultsIn inserted")

        print("Inserting med inventory...")
        med_inv_entries = insert_med_inv(conn)
        print(f"  -> {len(med_inv_entries)} medInv rows")

        print("Inserting medDisp (dispensed meds)...")
        med_disp_entries = insert_med_disp(conn, med_inv_entries, all_emps)
        print(f"  -> {len(med_disp_entries)} medDisp rows")

        print("Inserting prescriptions (prescribedByDoc)...")
        insert_prescribed_by_doc(conn, med_inv_entries, med_disp_entries, doctors, patient_ids)
        print("  -> prescribedByDoc inserted")

        print("Inserting treatedByDoc...")
        insert_treated_by_doc(conn, doctors, patient_ids)
        print("  -> treatedByDoc inserted")

        print("Inserting triagedByNurse...")
        insert_triaged_by_nurse(conn, nurses, patient_ids)
        print("  -> triagedByNurse inserted")

        print("\nDone. Database is now populated with consistent demo data.")

    finally:
        conn.close()


if __name__ == "__main__":
    main()
