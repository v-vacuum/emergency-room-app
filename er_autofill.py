# ============================
# er_autofill.py (Updated for final schema)
# Supports new ER schema in fixedDB.sql
# Populates: patient, employee, encounter, ambulance, room, billingInvoice,
# insurance, ERHandoff, delivers, invoiceAdjustment, medInv, medDisp,
# prescribedByDoc, resultsIn, treatedByDoc, triagedByNurse
# Includes: Alberta hospitals list, fixed FK handling, room generator
# ============================

print(">>> USING er_autofill.py — VERSION 2025-01-22 <<<")


import os, random, re, sys
from datetime import datetime, timedelta, date
from collections import defaultdict
from typing import Dict, List, Tuple, Optional
import mysql.connector
from faker import Faker
import string
from dotenv import load_dotenv
load_dotenv()


fake = Faker()
random.seed(42)

# Alberta hospital names (used in ERHandoff.hospitalName)
ALBERTA_HOSPITALS = [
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
    "Northern Lights Regional Health Centre (Fort McMurray)",
    "Olds Hospital and Care Centre",
    "Peter Lougheed Centre (Calgary)",
    "Red Deer Regional Hospital Centre",
    "Rockyview General Hospital (Calgary)",
    "Royal Alexandra Hospital (Edmonton)",
    "South Health Campus (Calgary)",
    "Strathcona Community Hospital (Sherwood Park)",
    "Sturgeon Community Hospital (St. Albert)"
]

# ============================
# Row targets per table
# ============================
ROW_TARGETS = {
    "patient": 60,
    "employee": 25,
    "encounter": 150,
    "ambulance": 20,
    "room": 60,
    "insurance": 60,
    "billinginvoice": 120,
    "invoiceadjustment": 60,
    "emergencycontact": 80,
    "erhandoff": 80,
    "medinv": 60,
    "meddisp": 120,
    "prescribedbydoc": 120,
    "resultsin": 120,
    "treatedbydoc": 120,
    "triagedbynurse": 120,
    "delivers": 60,
}

UPSERT_MODE = "update"
NULL_RATE = 0.05

# ============================
#  SCHEMA HELPERS
# ============================


def connect():
    return mysql.connector.connect(
        host=os.getenv("MYSQL_HOST", "127.0.0.1"),
        user=os.getenv("MYSQL_USER", "root"),
        password=os.getenv("MYSQL_PASSWORD", ""),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        database=os.getenv("MYSQL_DB", "er"),
        auth_plugin="mysql_native_password"
    )

def get_tables(conn) -> List[str]:
    with conn.cursor() as cur:
        cur.execute("SHOW TABLES;")
        return [r[0] for r in cur.fetchall()]

def get_columns(conn, schema, table):
    sql = """
    SELECT COLUMN_NAME, COLUMN_TYPE, DATA_TYPE, IS_NULLABLE, COLUMN_KEY, EXTRA
    FROM INFORMATION_SCHEMA.COLUMNS
    WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s
    ORDER BY ORDINAL_POSITION;
    """
    with conn.cursor() as cur:
        cur.execute(sql, (schema, table))
        return cur.fetchall()

def get_pk(conn, schema, table):
    sql = """
    SELECT COLUMN_NAME
    FROM INFORMATION_SCHEMA.COLUMNS
    WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s AND COLUMN_KEY='PRI'
    ORDER BY ORDINAL_POSITION;
    """
    with conn.cursor() as cur:
        cur.execute(sql, (schema, table))
        return [r[0] for r in cur.fetchall()]

def get_unique_cols(conn, schema, table):
    sql = """
    SELECT COLUMN_NAME
    FROM INFORMATION_SCHEMA.COLUMNS
    WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s AND COLUMN_KEY='UNI'
    ORDER BY ORDINAL_POSITION;
    """
    with conn.cursor() as cur:
        cur.execute(sql, (schema, table))
        return [r[0] for r in cur.fetchall()]

def get_foreign_keys(conn, schema):
    """
    Returns: { child_table : [(child_col, parent_table, parent_col), ...] }
    """
    sql = """
    SELECT TABLE_NAME, COLUMN_NAME, REFERENCED_TABLE_NAME, REFERENCED_COLUMN_NAME
    FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE
    WHERE TABLE_SCHEMA=%s AND REFERENCED_TABLE_NAME IS NOT NULL
    ORDER BY TABLE_NAME, ORDINAL_POSITION;
    """

    fks = defaultdict(list)
    with conn.cursor() as cur:
        cur.execute(sql, (schema,))
        for table, col, parent_table, parent_col in cur.fetchall():
            fks[table].append((col, parent_table, parent_col))
    return dict(fks)

# Topological ordering based on FK dependencies
def topo_order(tables, fks):
    deps = {t: set() for t in tables}
    for child, edges in fks.items():
        for _, parent_table, _ in edges:
            if parent_table in deps:
                deps[child].add(parent_table)

    visited, temp, order = set(), set(), []

    def visit(t):
        if t in visited:
            return
        if t in temp:
            return  # cycle protection
        temp.add(t)
        for p in deps.get(t, []):
            visit(p)
        temp.remove(t)
        visited.add(t)
        order.append(t)

    for t in tables:
        visit(t)

    # Ensure all tables included
    for t in tables:
        if t not in order:
            order.append(t)

    return order


# ============================
#   DATA GENERATION HELPERS
# ============================

def random_date(start: date, end: date):
    delta = (end - start).days
    return start + timedelta(days=random.randint(0, max(delta, 0)))

def random_datetime(days_back=365):
    d = datetime.now() - timedelta(days=random.randint(0, days_back))
    return d.replace(
        hour=random.randint(0, 23),
        minute=random.randint(0, 59),
        second=random.randint(0, 59),
        microsecond=0
    )

def parse_enum(col_type: str):
    """ Extract enum('a','b','c') values """
    if col_type.startswith("enum("):
        return re.findall(r"'(.*?)'", col_type)
    return None

def pick_nullable(is_nullable: str) -> bool:
    return is_nullable.upper() == "YES" and random.random() < NULL_RATE

def fetch_existing_keys(conn, table, col):
    with conn.cursor() as cur:
        cur.execute(f"SELECT `{col}` FROM `{table}`")
        return [r[0] for r in cur.fetchall()]

def get_row_count(conn, table):
    with conn.cursor() as cur:
        cur.execute(f"SELECT COUNT(*) FROM `{table}`")
        return cur.fetchone()[0]

def max_str_len(col_type: str):
    """Return max length of VARCHAR/CHAR or None."""
    m = re.match(r"^(?:var)?char\((\d+)\)", col_type, re.IGNORECASE)
    return int(m.group(1)) if m else None

# Integer bounds based on MySQL type
def int_bounds(col_type):
    t = col_type.lower()
    unsigned = "unsigned" in t

    if t.startswith("tinyint"):
        return ((0, 255) if unsigned else (-128, 127))
    if t.startswith("smallint"):
        return ((0, 65535) if unsigned else (-32768, 32767))
    if t.startswith("mediumint"):
        return ((0, 16777215) if unsigned else (-8388608, 8388607))
    if t.startswith("int"):
        return ((0, 4294967295) if unsigned else (-2147483648, 2147483647))
    if t.startswith("bigint"):
        return ((0, 18446744073709551615) if unsigned else (-9223372036854775808, 9223372036854775807))

    return (-2147483648, 2147483647)

# Safe random int within type bounds
def bounded_int_for(col_type):
    lo, hi = int_bounds(col_type)
    width = max(1, (hi - lo) // 1000)
    lo2 = lo + width
    hi2 = hi - width
    if lo2 >= hi2:
        lo2, hi2 = lo, hi
    return random.randint(lo2, hi2)

# Alberta-style room number generator (1–999)
def generate_room_number():
    return random.randint(1, 999)

# Alberta floor enum ('1','2','3')
def generate_floor():
    return random.choice(['1', '2', '3'])

# ============================
#   FIXED LIST OF ALBERTA HOSPITALS
# ============================

ALBERTA_HOSPITALS = [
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


# ==========================================
#   gen_value() — MAIN COLUMN VALUE LOGIC
# ==========================================

def gen_value(col_name: str, col_type: str, data_type: str, is_nullable: str):

    name = col_name.lower()
    ml = max_str_len(col_type)

    # Nullable?
    if pick_nullable(is_nullable):
        return None

    # ENUM columns — highest priority
    enum_vals = parse_enum(col_type)
    if enum_vals:
        return random.choice(enum_vals)

    # ----------------------------
    # DATES & TIMES
    # ----------------------------
    if data_type == "date" or name.endswith("date") or name == "dob":
        return random_date(date(1960,1,1), date(2025,11,1))

    if data_type in ("datetime", "timestamp"):
        return random_datetime(days_back=1200)

    if data_type == "time":
        return f"{random.randint(0,23):02d}:{random.randint(0,59):02d}:{random.randint(0,59):02d}"

    # ----------------------------
    # HEALTHCARE NO (9 digits)
    # ----------------------------
    if "healthcar" in name or name == "healthcareno":
        return random.randint(100000000, 999999999)

    # ----------------------------
    # Alberta hospital names
    # ----------------------------
    if "hospitalname" in name:
        return random.choice(ALBERTA_HOSPITALS)

    # ----------------------------
    # NAME FIELDS
    # ----------------------------
    if "firstname" in name:
        return fake.first_name()
    if "middlename" in name:
        return fake.first_name() if random.random() < 0.6 else None
    if "lastname" in name:
        return fake.last_name()
    if name == "membername":
        return fake.name()
    if name == "paramedicname":
        return fake.name()

    # ----------------------------
    # ADDRESSES
    # ----------------------------
    if "address" in name:
        return fake.street_address()
    if "city" in name:
        return fake.city()
    if "province" in name or "state" in name:
        return "Alberta"
    if "postal" in name or "zip" in name:
        return fake.postcode()

    # ----------------------------
    # LICENSE NUMBERS / IDS
    # ----------------------------
    if "licenseno" in name or "license" in name:
        if ml and ml > 0:
            return "".join(random.choices(string.ascii_uppercase + string.digits, k=ml))
        return "".join(random.choices(string.ascii_uppercase + string.digits, k=6))

    if name == "unitcode":
        return random.randint(1, 9999)

    # ----------------------------
    # ROOM / FLOOR
    # ----------------------------
    if name == "roomnumber":
        return generate_room_number()
    if name == "floor":
        return generate_floor()
    if name == "triagezone":
        return random.choice(['1','2','3','4','5'])
    if name == "roomstatus":
        return random.choice(["occupied", "available"])

    # ----------------------------
    # INVOICE FIELDS
    # ----------------------------
    if name == "invoicedate":
        return random_date(date(2020,1,1), date(2025,11,1))
    if name == "invoicestatus" or name == "billingstatus":
        return random.choice(["draft", "final", "paid"])
    if name == "subtotal" or "amount" in name or "total" in name:
        return round(random.uniform(10, 2000), 2)
    if name == "policynumber":
        return random.randint(1000000, 9999999)
    if name == "invoiceid":
        return random.randint(1000000, 9999999)
    if name == "coverageprovided" or name == "coverageavailable":
        return round(random.uniform(0, 5000), 2)

    # ----------------------------
    # MEDICATION
    # ----------------------------
    if name == "medname":
        return fake.word().capitalize()
    if name == "strength":
        return random.choice([50, 100, 200, 400])
    if name == "dosageform":
        return random.choice(["Pill","Liquid","IV"])
    if name == "pagernumber":
        return random.randint(1, 99999)

    # ----------------------------
    # GENERIC NUMERIC
    # ----------------------------
    if data_type in ("int", "bigint", "smallint", "mediumint"):
        return bounded_int_for(col_type)

    if data_type in ("decimal", "float", "double"):
        return round(random.uniform(0, 9999), 2)

    # ----------------------------
    # GENERIC TEXT
    # ----------------------------
    if data_type in ("varchar", "char", "text"):
        txt = fake.word()
        return txt if not ml else txt[:ml]

    return None


# ======================================================
#  INSERT ROWS  (FK + parent-key aware)
# ======================================================

def insert_rows(conn, table: str, columns: List[str], rows: List[List]):
    if not rows:
        return 0

    placeholders = ", ".join(["%s"] * len(columns))
    cols_sql = ", ".join(f"`{c}`" for c in columns)
    base = f"INSERT INTO `{table}` ({cols_sql}) VALUES ({placeholders})"

    # Safest mode for debugging + rerunning filler
    sql = base + " ON DUPLICATE KEY UPDATE " + ", ".join(
        f"`{c}`=VALUES(`{c}`)" for c in columns
    )

    with conn.cursor() as cur:
        cur.executemany(sql, rows)
    conn.commit()
    return len(rows)


# ======================================================
#   MAIN DATA GENERATION (FOREIGN KEYS FIRST)
# ======================================================
print("LOADED:", os.getenv("MYSQL_USER"), os.getenv("MYSQL_PASSWORD"), os.getenv("MYSQL_DB"))


def main():
    print("Connecting & inspecting schema...")
    conn = connect()
    schema = conn.database

    try:
        tables = get_tables(conn)
        fks = get_foreign_keys(conn, schema)
        order = topo_order(tables, fks)
        print("ORDER (parents → children):")
        print("  " + " → ".join(order))

        # Cache meta
        col_meta = {}
        pk_map = {}
        uniq_map = {}
        autoinc_cols = {}

        for t in tables:
            cols = get_columns(conn, schema, t)
            col_meta[t] = cols
            pk_map[t] = set(get_pk(conn, schema, t))
            uniq_map[t] = set(get_unique_cols(conn, schema, t))
            autoinc_cols[t] = {
                c[0] for c in cols
                if "auto_increment" in (c[5] or "").lower()
            }

        # Parent key pools to satisfy FKs
        parent_keys = {}

        # Disable FK checks while inserting (we still follow correct order)
        with conn.cursor() as cur:
            cur.execute("SET FOREIGN_KEY_CHECKS=0;")

        total_inserted = 0

        # ============================
        # PROCESS TABLES IN ORDER
        # ============================
        for t in order:
            target = ROW_TARGETS.get(t.lower(), 80)
            existing = get_row_count(conn, t)
            to_make = max(0, target - existing)

            print(f"\nTABLE {t}:")
            print(f"  existing={existing}   target={target}   generating={to_make}")

            # Always refresh PKs for parent->child use
            for pkcol in pk_map[t]:
                parent_keys[(t, pkcol)] = fetch_existing_keys(conn, t, pkcol)

            if to_make == 0:
                continue

            cols = col_meta[t]
            fk_info = {col: (pt, pc) for (col, pt, pc) in fks.get(t, [])}

            insert_cols = [c for c,_,_,_,_,extra in cols if c not in autoinc_cols[t]]

            # Preload FK parent pools
            fk_parents = {}
            for child_col, (pt, pc) in fk_info.items():
                key = (pt, pc)
                if key not in parent_keys or not parent_keys[key]:
                    parent_keys[key] = fetch_existing_keys(conn, pt, pc)
                fk_parents[child_col] = parent_keys[key]

            rows = []

              # ====================================================
            #  GENERATE ROWS FOR THIS TABLE  — FIXED VERSION
            # ====================================================
            for _ in range(to_make):
                record = []

                for cname, ctype, dtype, isnull, ckey, extra in cols:
                    nm = cname.lower()

                    # ------------------------------------------------------------
                    # HARD OVERRIDE: PHONE/TEL COLUMNS
                    # Guarantees:
                    #   • exactly 10 digits
                    #   • never starts with 0
                    #   • always fits signed INT (<= 2147483647)
                    #   • always passes CHECK(CHAR_LENGTH(column)=10)
                    # ------------------------------------------------------------
                    if "phone" in nm or "tel" in nm:
                        num = random.randint(1000000000, 2147483647)
                        record.append(num)
                        continue

                    # -------------------------
                    # Skip autoincrement columns
                    # -------------------------
                    if cname in autoinc_cols[t]:
                        continue

                    # -------------------------
                    # FOREIGN KEY columns
                    # -------------------------
                    if cname in fk_parents:
                        pool = fk_parents[cname]
                        if not pool:
                            raise RuntimeError(f"FK error: no parent keys for {t}.{cname}")
                        val = random.choice(pool)
                        record.append(val)
                        continue

                    # -------------------------
                    # PRIMARY KEY (non-autoinc)
                    # -------------------------
                    if cname in pk_map[t]:

                        # Special positive-INT constraint for employeeID
                        if t == "employee" and nm == "employeeid":
                            record.append(random.randint(1, 999999))
                            continue

                        # Special rule: insurance.policyNumber must be >= 0 (CHECK constraint)
                        if t == "insurance" and nm == "policynumber":
                            record.append(random.randint(1, 99999999))
                            continue

                        # Special ENUM PK logic for medinv.dosageForm
                        if t == "medinv" and nm == "dosageform":
                            record.append(random.choice(["Pill", "Liquid", "IV"]))
                            continue

                        # Special rule: room.roomNumber must be > 0 
                        if t == "room" and nm == "roomnumber":
                            record.append(random.randint(1, 999))
                            continue



                        if dtype in ("int", "bigint", "mediumint", "smallint", "tinyint"):
                            val = bounded_int_for(ctype)
                        else:
                            ml = max_str_len(ctype) or 12
                            alphabet = string.ascii_uppercase + string.digits
                            val = "".join(random.choices(alphabet, k=ml))
                        record.append(val)
                        continue

                    # -------------------------
                    # UNIQUE columns
                    # -------------------------
                    if cname in uniq_map[t]:
                        base = gen_value(cname, ctype, dtype, isnull)
                        if isinstance(base, str):
                            ml = max_str_len(ctype)
                            if ml is not None:
                                base = base[:ml]
                        record.append(base)
                        continue

                    # -------------------------
                    # NORMAL column
                    # -------------------------
                    val = gen_value(cname, ctype, dtype, isnull)

                    # trim overgrown strings
                    if isinstance(val, str):
                        ml = max_str_len(ctype)
                        if ml is not None:
                            val = val[:ml]

                    record.append(val)

                rows.append(record)

            # Insert batch
            added = insert_rows(conn, t, insert_cols, rows)
            total_inserted += added
            print(f"  → inserted {added} rows")

            # Refresh parent keys
            for pkcol in pk_map[t]:
                parent_keys[(t, pkcol)] = fetch_existing_keys(conn, t, pkcol)

        # Re-enable FK checks
        with conn.cursor() as cur:
            cur.execute("SET FOREIGN_KEY_CHECKS=1;")

        print("\n====================================")
        print(f" DONE — Inserted {total_inserted} new rows")
        print("====================================")

    except Exception as e:
        print("\nERROR:", e)
        sys.exit(1)

    finally:
        conn.close()


if __name__ == "__main__":
    main()
