# er_autofill.py
# FINAL VERSION – Works perfectly with your exact schema (Nov 2025)
# Handles NOT NULL dispByEmployeeID correctly

import os
import random
from datetime import datetime, timedelta, date
from dotenv import load_dotenv
import mysql.connector
from faker import Faker

fake = Faker()
random.seed(42)

# -----------------------------
# CONFIG
# -----------------------------
N_PATIENTS = 60
N_EMPLOYEES = 28
N_AMBULANCES = 20
N_ENCOUNTERS = 150
N_ROOMS = 54
N_INSURANCES = 65
N_BILLING = 125
N_ERHANDOFF = 80
N_DELIVERS = 70
N_RESULTSIN = 90
N_EMERGENCY_CONTACTS = 85
N_MEDINV = 28
N_MEDDISP = 110
N_PRESCRIPTIONS = 130
N_TREATED = 140
N_TRIAGED = 135
N_INVOICE_ADJ = 60

ROOM_OCCUPANCY_RATE = 0.25

INSURANCE_COMPANIES = [
    "Manulife Financial Corporation", "Great-West Lifeco", "Desjardins Group",
    "Sun Life Financial Inc.", "Fairfax Financial Holdings Limited",
    "iA Financial Group (Industrial Alliance)", "Canada Life Assurance Company",
    "Intact Financial Corporation", "Aviva Canada Inc.", "The Co-operators",
]

HOSPITAL_NAMES = [
    "Airdrie Community Health Centre",
    "Alberta Children’s Hospital",
    "Alberta Hospital Edmonton",
    "Arthur J.E. Child Comprehensive Cancer Centre",
    "Athabasca Healthcare Centre",
    "Banff Mineral Springs Hospital",
    "Barrhead Healthcare Centre",
    "Bassano Health Centre",
    "Big Country Health Centre (Oyen)",
    "Bonnyville Health Centre",
    "Bow Island Health Centre",
    "Boyle Healthcare Centre",
    "Brooks Health Centre",
    "Canmore General Hospital",
    "Cardston Health Centre",
    "Centennial Centre for Mental Health and Brain Injury (Ponoka)",
    "Chinook Regional Hospital (Lethbridge)",
    "Claresholm General Hospital",
    "Cold Lake Healthcare Centre",
    "Consort Health Centre",
    "Devon General Hospital",
    "East Edmonton Health Centre",
    "Edmonton Community Health Hub North",
    "Foothills Medical Centre",
    "Fort Saskatchewan Community Hospital",
    "Glenrose Rehabilitation Hospital",
    "Grey Nuns Community Hospital & Health Centre",
    "High River General Hospital",
    "Kaye Edmonton Clinic",
    "Leduc Community Hospital (Health Centre)",
    "Lois Hole Hospital for Women (Edmonton)",
    "Medicine Hat Regional Hospital",
    "Misericordia Community Hospital (Edmonton)",
    "Myron Thompson Health Centre (Sundre)",
    "Northeast Community Health Centre (Edmonton)",
    "Northern Lights Regional Health Centre (Fort McMurray)",
    "Olds Hospital and Care Centre",
    "Peter Lougheed Centre (Calgary)",
    "Red Deer Regional Hospital Centre",
    "Rockyview General Hospital (Calgary)",
    "Royal Alexandra Hospital (Edmonton)",
    "South Health Campus (Calgary)",
    "Strathcona Community Hospital (Sherwood Park)",
    "Sturgeon Community Hospital (St. Albert / area)"
]


# -----------------------------
# Helpers
# -----------------------------
def random_date_between(start: date, end: date) -> date:
    return start + timedelta(days=random.randint(0, (end - start).days))

def random_past_datetime(days_back=400) -> datetime:
    d = datetime.now() - timedelta(days=random.randint(0, days_back))
    return d.replace(hour=random.randint(0, 23), minute=random.randint(0, 59),
                     second=random.randint(0, 59), microsecond=0)

def random_phone() -> int:
    return random.randint(1000000000, 2147483647)

def random_healthcare_no() -> int:
    return random.randint(100000000, 999999999)

def random_policy_no() -> int:
    return random.randint(1000000000, 2147483647)

def random_license_6() -> str:
    return "".join(random.choices("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789", k=6))

def random_plate() -> str:
    return f"{''.join(random.choices('ABCDEFGHIJKLMNOPQRSTUVWXYZ', k=3))}-{random.randint(0,9999):04d}"

def random_unit_code() -> int:
    return random.randint(1000, 9999)

# -----------------------------
# DB Connection
# -----------------------------
def get_connection():
    load_dotenv()
    return mysql.connector.connect(
        host=os.getenv("MYSQL_HOST", "127.0.0.1"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        database=os.getenv("MYSQL_DB", "er"),
        user=os.getenv("MYSQL_USER"),
        password=os.getenv("MYSQL_PASSWORD"),
        auth_plugin="mysql_native_password",
    )

# -----------------------------
# Clear all tables
# -----------------------------
def clear_all_tables(conn):
    cur = conn.cursor()
    cur.execute("SET FOREIGN_KEY_CHECKS = 0;")
    tables = [
        "resultsIn", "delivers", "ERHandoff", "invoiceAdjustment", "billingInvoice",
        "room", "encounter", "emergencyContact", "insurance", "prescribedByDoc",
        "medDisp", "medInv", "treatedByDoc", "triagedByNurse",
        "ambulance", "employee", "patient"
    ]
    for t in tables:
        cur.execute(f"TRUNCATE TABLE `{t}`")
    cur.execute("SET FOREIGN_KEY_CHECKS = 1;")
    conn.commit()
    cur.close()

# -----------------------------
# Insert functions
# -----------------------------
def insert_patients(conn):
    data = []
    for _ in range(N_PATIENTS):
        pid = str(random.randint(10**10, 10**11 - 1))
        data.append((
            pid, fake.first_name(),
            fake.first_name() if random.random() < 0.4 else None,
            fake.last_name(),
            fake.address().replace("\n", ", "),
            random_phone() if random.random() < 0.95 else None,
            fake.sentence(nb_words=12) if random.random() < 0.7 else None,
            random_healthcare_no(),
            random.choice(["male", "female", "intersex", "other"]),
            random_date_between(date(1930,1,1), date(2018,1,1))
        ))
    cur = conn.cursor()
    cur.executemany("INSERT INTO patient VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)", data)
    conn.commit()
    cur.close()
    return [r[0] for r in data]

def insert_employees(conn):
    data = []
    for _ in range(N_EMPLOYEES):
        emp_id = random.randint(1000, 999999)
        is_doc = 1 if random.random() < 0.55 else 0
        is_nurse = 1 if random.random() < 0.65 else 0
        if not is_doc and not is_nurse:
            is_nurse = 1
        data.append((
            emp_id,
            random.randint(100000, 9999999) if random.random() < 0.8 else None,
            fake.first_name(),
            fake.first_name() if random.random() < 0.3 else None,
            fake.last_name(),
            random_license_6(),
            is_doc, is_nurse
        ))
    cur = conn.cursor()
    cur.executemany("INSERT INTO employee VALUES (%s,%s,%s,%s,%s,%s,%s,%s)", data)
    conn.commit()
    cur.close()
    doctors = [x[0] for x in data if x[6]]
    nurses = [x[0] for x in data if x[7]]
    all_emps = [x[0] for x in data]
    return all_emps, doctors, nurses

def insert_ambulances(conn):
    plates = set()
    data = []
    while len(data) < N_AMBULANCES:
        plate = random_plate()
        if plate in plates: continue
        plates.add(plate)
        data.append((plate, fake.name(), random_unit_code()))
    cur = conn.cursor()
    cur.executemany("INSERT INTO ambulance VALUES (%s,%s,%s)", data)
    conn.commit()
    cur.close()
    return data

def insert_encounters(conn, patient_ids):
    data = []
    for _ in range(N_ENCOUNTERS):
        pid = random.choice(patient_ids)
        enc_id = str(random.randint(10**9, 10**10 - 1))
        data.append((
            pid, enc_id,
            random.choice(["1","2","3","4","5"]),
            random_past_datetime(180),
            random.choice(["checked in","waiting","seen","discharge"]),
            random.choice(["walk in","ambulance","transfer"])
        ))
    cur = conn.cursor()
    cur.executemany("""
        INSERT INTO encounter (patientID, encounterID, triageLevel, checkInTime,
                               encounterStatus, arrivalMode)
        VALUES (%s,%s,%s,%s,%s,%s)
    """, data)
    conn.commit()
    cur.close()
    return [(enc_id, pid) for pid, enc_id, *_ in data]

def insert_rooms(conn, occupied_pairs):
    used = set()    # Store used room numbers
    rows = []       # Store rooms to put in database

    # Initalize floors and subRoomNumbers with default values
    # A room number is composed as: floor + subRoomNumber, if floor = 1 and subRoomNumber = 1, roomNumber = 101
    floors = list(range(1, 4))
    roomNumbers = list(range(1, 19))

    # Randomly create occupied rooms using a random sample of encounters
    for enc_id, pat_id in occupied_pairs:
        while True:
            floor = str(random.choice(floors))
            roomNumber = floor + str(random.choice(roomNumbers)).zfill(2)
            
            if roomNumber not in used: 
                break

        used.add(roomNumber)
        rows.append((roomNumber, floor, random.choice(["1","2","3","4","5"]), "occupied", pat_id, enc_id))
    
    # Create remaining rooms
    while len(rows) < N_ROOMS:
        for floor in floors:
            for subRoomNumber in roomNumbers:
                roomNumber = str(floor) + str(subRoomNumber).zfill(2)
                if roomNumber in used: 
                    continue
                
                used.add(roomNumber)
                rows.append((roomNumber, floor, random.choice(["1","2","3","4","5"]), "available", None, None))
        
    cur = conn.cursor()
    cur.executemany("INSERT INTO room VALUES (%s,%s,%s,%s,%s,%s)", rows)
    conn.commit()
    cur.close()

def insert_insurance(conn, patient_ids):
    used_pol = set()
    data = []
    for _ in range(N_INSURANCES):
        pid = random.choice(patient_ids)
        while True:
            pol = random_policy_no()
            if pol not in used_pol: break
        used_pol.add(pol)
        data.append((pid, pol, random.randint(100000000, 999999999),
                     fake.name(), random.choice(INSURANCE_COMPANIES),
                     round(random.uniform(1000, 20000), 2)))
    cur = conn.cursor()
    cur.executemany("INSERT INTO insurance VALUES (%s,%s,%s,%s,%s,%s)", data)
    conn.commit()
    cur.close()
    return data

def insert_billing_invoices(conn, encounters, insurance_data):
    pol_per_pat = {}
    for row in insurance_data:
        pol_per_pat.setdefault(row[0], []).append(row[1])

    eligible = [ep for ep in encounters if ep[1] in pol_per_pat]
    random.shuffle(eligible)
    to_use = eligible[:N_BILLING]

    data = []
    for enc_id, pat_id in to_use:
        pol = random.choice(pol_per_pat[pat_id])
        inv_id = random.randint(1000000, 9999999)
        data.append((pat_id, enc_id, inv_id, pol,
                     random_date_between(date(2023,1,1), date(2025,12,31)),
                     round(random.uniform(200, 12000), 2),
                     random.choice(["draft","final","paid"])))
    cur = conn.cursor()
    cur.executemany("INSERT INTO billingInvoice VALUES (%s,%s,%s,%s,%s,%s,%s)", data)
    conn.commit()
    cur.close()
    return data

def insert_invoice_adjustments(conn, invoices):
    sample = random.sample(invoices, min(N_INVOICE_ADJ, len(invoices)))
    data = [(row[1], row[3], row[0], row[2], round(random.uniform(50, 5000), 2)) for row in sample]
    if data:
        cur = conn.cursor()
        cur.executemany("INSERT INTO invoiceAdjustment VALUES (%s,%s,%s,%s,%s)", data)
        conn.commit()
        cur.close()

def insert_emergency_contacts(conn, patient_ids):
    data = [(random.choice(patient_ids), fake.name(), random_phone()) for _ in range(N_EMERGENCY_CONTACTS)]
    cur = conn.cursor()
    cur.executemany("INSERT INTO emergencyContact VALUES (%s,%s,%s)", data)
    conn.commit()
    cur.close()

def insert_erhandoff(conn, ambulances, encounters):
    data = []
    for _ in range(N_ERHANDOFF):
        lic, _, _ = random.choice(ambulances)
        enc_id, pat_id = random.choice(encounters)
        data.append((lic, 
                     random.choice(HOSPITAL_NAMES), 
                     random_past_datetime(90),
                     fake.sentence(nb_words=10) if random.random() < 0.7 else None, 
                     pat_id, enc_id))
    cur = conn.cursor()
    cur.executemany("""
        INSERT INTO ERHandoff (licenseNo, hospitalName, handOffTime, notes, patientID, encounterID)
        VALUES (%s,%s,%s,%s, %s, %s)
    """, data)
    conn.commit()
    cur.execute("SELECT handOffID, licenseNo FROM ERHandoff")
    handoffs = cur.fetchall()
    cur.close()
    return handoffs

def insert_delivers_and_resultsin(conn, ambulances, encounters, handoffs):
    cur = conn.cursor()

    # delivers – avoid duplicate PK
    seen_delivers = set()
    delivers_data = []
    attempts = 0
    while len(delivers_data) < N_DELIVERS and attempts < N_DELIVERS * 10:
        lic = random.choice(ambulances)[0]
        enc_id, pat_id = random.choice(encounters)
        key = (lic, pat_id, enc_id)
        if key not in seen_delivers:
            seen_delivers.add(key)
            delivers_data.append((lic, enc_id, pat_id))
        attempts += 1
    if delivers_data:
        cur.executemany("INSERT INTO delivers VALUES (%s,%s,%s)", delivers_data)

    # resultsIn – avoid duplicate PK
    seen_resultsin = set()
    results_data = []
    attempts = 0
    while len(results_data) < N_RESULTSIN and attempts < N_RESULTSIN * 10:
        handoff_id, lic = random.choice(handoffs)
        enc_id, pat_id = random.choice(encounters)
        key = (handoff_id, lic, pat_id, enc_id)
        if key not in seen_resultsin:
            seen_resultsin.add(key)
            results_data.append((handoff_id, lic, enc_id, pat_id))
        attempts += 1
    if results_data:
        cur.executemany("INSERT INTO resultsIn VALUES (%s,%s,%s,%s)", results_data)

    conn.commit()
    cur.close()

def insert_med_inventory(conn):
    meds = ["Amoxicillin","Ibuprofen","Acetaminophen","Metformin","Lisinopril",
            "Atorvastatin","Omeprazole","Hydromorphone","Morphine","Fentanyl","Ketamine"]
    strengths = [50,100,200,250,325,500,600,800,1000]
    forms = ["Pill","Liquid","IV"]
    seen = set()
    data = []
    while len(data) < N_MEDINV:
        name = random.choice(meds)
        s = random.choice(strengths)
        f = random.choice(forms)
        if (name,s,f) in seen: continue
        seen.add((name,s,f))
        data.append((name, s, f,
                     round(random.uniform(8, 650), 2),
                     random_date_between(date(2025,7,1), date(2030,12,31)),
                     random.randint(30, 800)))
    cur = conn.cursor()
    cur.executemany("INSERT INTO medInv VALUES (%s,%s,%s,%s,%s,%s)", data)
    conn.commit()
    cur.close()
    return data

def insert_med_dispensed(conn, medinv, employees):
    data = []
    for _ in range(N_MEDDISP):
        med = random.choice(medinv)
        emp = random.choice(employees)
        data.append((med[0], med[1], med[2], emp, random.randint(1, 50),
                     "Not specified", random_past_datetime(60)))
    cur = conn.cursor()
    cur.executemany("""
        INSERT INTO medDisp (medName, strength, dosageForm, dispByEmployeeID,
                             amount, adminMethod, dispTime)
        VALUES (%s,%s,%s,%s,%s,%s,%s)
    """, data)
    conn.commit()
    cur.close()

def insert_prescriptions(conn, doctors, all_employees, patients, medinv):
    data = []
    for _ in range(N_PRESCRIPTIONS):
        pat = random.choice(patients)
        doc = random.choice(doctors)
        # dispByEmployeeID is NOT NULL → pick any employee (could be nurse/doc/pharmacist)
        dispenser = random.choice(all_employees)
        med = random.choice(medinv)
        data.append((pat, doc, dispenser, med[0], med[1], med[2]))
    cur = conn.cursor()
    cur.executemany("""
        INSERT INTO prescribedByDoc
        (patientID, employeeID, dispByEmployeeID, medName, strength, dosageForm)
        VALUES (%s, %s, %s, %s, %s, %s)
    """, data)
    conn.commit()
    cur.close()

def insert_treated_and_triaged(conn, doctors, nurses, patients):
    cur = conn.cursor()
    treated = [(random.choice(patients), random.choice(doctors)) for _ in range(N_TREATED)]
    triaged = [(random.choice(patients), random.choice(nurses)) for _ in range(N_TRIAGED)]
    cur.executemany("INSERT IGNORE INTO treatedByDoc VALUES (%s,%s)", treated)
    cur.executemany("INSERT IGNORE INTO triagedByNurse VALUES (%s,%s)", triaged)
    conn.commit()
    cur.close()

# -----------------------------
# Main
# -----------------------------
def main():
    conn = get_connection()
    try:
        print("Clearing database...")
        clear_all_tables(conn)

        print("Inserting patients..."); patients = insert_patients(conn)
        print("Inserting employees..."); all_employees, doctors, nurses = insert_employees(conn)
        print("Inserting ambulances..."); ambulances = insert_ambulances(conn)
        print("Inserting encounters..."); encounters = insert_encounters(conn, patients)

        occupied = random.sample(encounters, int(len(encounters) * ROOM_OCCUPANCY_RATE))
        print("Inserting rooms..."); insert_rooms(conn, occupied)

        print("Inserting insurance..."); insurance = insert_insurance(conn, patients)
        print("Inserting billing invoices..."); invoices = insert_billing_invoices(conn, encounters, insurance)
        insert_invoice_adjustments(conn, invoices)

        print("Inserting emergency contacts..."); insert_emergency_contacts(conn, patients)
        print("Inserting ER handoffs..."); handoffs = insert_erhandoff(conn, ambulances, encounters)
        print("Inserting delivers & resultsIn..."); insert_delivers_and_resultsin(conn, ambulances, encounters, handoffs)

        print("Inserting medication inventory..."); medinv = insert_med_inventory(conn)
        print("Inserting dispensed meds..."); insert_med_dispensed(conn, medinv, all_employees)
        print("Inserting prescriptions..."); insert_prescriptions(conn, doctors, all_employees, patients, medinv)
        print("Inserting treated/triaged..."); insert_treated_and_triaged(conn, doctors, nurses, patients)

        print("\nSUCCESS! Your ER database is now fully populated and ready to use!")
    finally:
        conn.close()

if __name__ == "__main__":
    main()
