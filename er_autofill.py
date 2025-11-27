# er_autofill.py  (updated for final ER schema)
import os
import random
import re
import sys
from datetime import datetime, timedelta, date
from typing import Dict, List, Tuple, Optional

from dotenv import load_dotenv
import mysql.connector
from faker import Faker
import string

fake = Faker()
random.seed(42)

# -----------------------------
# CONFIG: target rows per table
# -----------------------------
ROW_TARGETS = {
    "patient": 60,
    "employee": 25,
    "encounter": 150,
    "room": 80,
    "ambulance": 20,
    "insurance": 60,
    "billinginvoice": 120,
    "emergencycontact": 80,
    "erhandoff": 80,
    "medinv": 60,
    "meddisp": 60,
    "invoiceadjustment": 60,
    "delivers": 60,
    "resultsin": 60,
    "prescribedbydoc": 60,
    "treatedbydoc": 60,
    "triagedbynurse": 60,
}

UPSERT_MODE = "update"   # "skip" | "update" | "error"
NULL_RATE = 0.05         # chance to leave nullable column as NULL

INSURANCE_COMPANIES = [
    "Manulife Financial Corporation",
    "Great-West Lifeco",
    "Desjardins Group",
    "Sun Life Financial Inc.",
    "Fairfax Financial Holdings Limited",
    "iA Financial Group",
    "Canada Life Assurance Company",
    "Intact Financial Corporation",
    "Aviva Canada Inc.",
    "The Co-operators",
]

COMMON_MEDICATIONS = [
    "Acetaminophen",
    "Ibuprofen",
    "Amoxicillin",
    "Metformin",
    "Amlodipine",
    "Lisinopril",
    "Atorvastatin",
    "Omeprazole",
    "Salbutamol",
]

STRENGTH_CHOICES = [50, 75, 100, 250, 500]
DOSAGE_FORMS = ["Pill", "Liquid", "IV"]

PLATE_CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"


# -----------------------------
# DB connection
# -----------------------------
def connect():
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
# Schema helpers
# -----------------------------
def get_tables(conn) -> List[str]:
    with conn.cursor() as cur:
        cur.execute("SHOW TABLES;")
        return [r[0] for r in cur.fetchall()]


def get_columns(conn, schema: str, table: str):
    sql = """
    SELECT COLUMN_NAME, COLUMN_TYPE, DATA_TYPE, IS_NULLABLE, COLUMN_KEY, EXTRA
    FROM INFORMATION_SCHEMA.COLUMNS
    WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s
    ORDER BY ORDINAL_POSITION;
    """
    with conn.cursor() as cur:
        cur.execute(sql, (schema, table))
        return cur.fetchall()


def get_pk(conn, schema: str, table: str) -> List[str]:
    sql = """
    SELECT COLUMN_NAME
    FROM INFORMATION_SCHEMA.COLUMNS
    WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s AND COLUMN_KEY='PRI'
    ORDER BY ORDINAL_POSITION;
    """
    with conn.cursor() as cur:
        cur.execute(sql, (schema, table))
        return [r[0] for r in cur.fetchall()]


def get_unique_cols(conn, schema: str, table: str) -> List[str]:
    sql = """
    SELECT COLUMN_NAME
    FROM INFORMATION_SCHEMA.COLUMNS
    WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s AND COLUMN_KEY='UNI'
    ORDER BY ORDINAL_POSITION;
    """
    with conn.cursor() as cur:
        cur.execute(sql, (schema, table))
        return [r[0] for r in cur.fetchall()]


def get_foreign_keys(conn, schema: str):
    """
    Returns a dict:
        {
          child_table: [
            {
              "constraint": <name>,
              "parent_table": <tbl>,
              "child_cols": [c1, c2, ...],
              "parent_cols": [p1, p2, ...],
            },
            ...
          ]
        }
    Handles composite foreign keys correctly by grouping on CONSTRAINT_NAME.
    """
    sql = """
    SELECT
      TABLE_NAME,
      CONSTRAINT_NAME,
      COLUMN_NAME,
      REFERENCED_TABLE_NAME,
      REFERENCED_COLUMN_NAME,
      ORDINAL_POSITION
    FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE
    WHERE TABLE_SCHEMA=%s
      AND REFERENCED_TABLE_NAME IS NOT NULL
    ORDER BY TABLE_NAME, CONSTRAINT_NAME, ORDINAL_POSITION;
    """
    groups_by_table: Dict[str, Dict[Tuple[str, str], Dict]] = {}

    with conn.cursor() as cur:
        cur.execute(sql, (schema,))
        for (
            table_name,
            constraint_name,
            column_name,
            ref_table,
            ref_column,
            _ord,
        ) in cur.fetchall():
            key = (constraint_name, ref_table)
            table_dict = groups_by_table.setdefault(table_name, {})
            grp = table_dict.setdefault(
                key,
                {
                    "constraint": constraint_name,
                    "parent_table": ref_table,
                    "child_cols": [],
                    "parent_cols": [],
                },
            )
            grp["child_cols"].append(column_name)
            grp["parent_cols"].append(ref_column)

    # convert inner dicts to lists
    result: Dict[str, List[Dict]] = {}
    for child_table, d in groups_by_table.items():
        result[child_table] = list(d.values())
    return result


def topo_order(tables: List[str], fks_by_table: Dict[str, List[Dict]]) -> List[str]:
    """Topologically order tables so parents come before children."""
    deps: Dict[str, set] = {t: set() for t in tables}
    for child, groups in fks_by_table.items():
        for g in groups:
            deps.setdefault(child, set()).add(g["parent_table"])

    visited, temp, order = set(), set(), []

    def visit(t: str):
        if t in visited:
            return
        if t in temp:
            return  # guard against cycles
        temp.add(t)
        for p in deps.get(t, []):
            if p in deps:
                visit(p)
        temp.remove(t)
        visited.add(t)
        order.append(t)

    for t in tables:
        visit(t)

    # ensure all are present
    for t in tables:
        if t not in order:
            order.append(t)
    return order


# -----------------------------
# Data helpers
# -----------------------------
def random_date(start: date, end: date) -> date:
    delta = (end - start).days
    return start + timedelta(days=random.randint(0, max(delta, 0)))


def random_datetime(days_back=365):
    d = datetime.now() - timedelta(days=random.randint(0, days_back))
    return d.replace(
        hour=random.randint(0, 23),
        minute=random.randint(0, 59),
        second=random.randint(0, 59),
        microsecond=0,
    )


def parse_enum(column_type: str) -> Optional[List[str]]:
    if column_type.startswith("enum("):
        items = re.findall(r"'(.*?)'", column_type)
        return items
    return None


def max_str_len(column_type: str):
    m = re.match(r"^(?:var)?char\((\d+)\)", column_type.strip(), re.IGNORECASE)
    return int(m.group(1)) if m else None


def make_code(maxlen: int, minlen: int = 4) -> str:
    L = max(minlen, min(maxlen, 24))
    alphabet = string.ascii_uppercase + string.digits
    return "".join(random.choices(alphabet, k=L))


def pick_nullable(is_nullable: str) -> bool:
    return is_nullable.upper() == "YES" and random.random() < NULL_RATE


def int_bounds_positive(column_type: str) -> Tuple[int, int]:
    """
    Return a positive range for MySQL integer types.
    We deliberately avoid negatives because our schema has only natural keys/counts.
    """
    t = column_type.lower()
    if t.startswith("tinyint"):
        return (0, 127)
    if t.startswith("smallint"):
        return (0, 32767)
    if t.startswith("mediumint"):
        return (0, 8388607)
    if t.startswith("int"):
        return (0, 2147483647)
    if t.startswith("bigint"):
        return (0, 9223372036854775807)
    return (0, 2147483647)


def positive_int_for(col_type: str, min_allowed: int = 0, max_cap: int = 9_999_999) -> int:
    lo, hi = int_bounds_positive(col_type)
    lo = max(lo, min_allowed)
    hi = min(hi, max_cap)
    if lo > hi:
        lo, hi = min_allowed, max_cap
    return random.randint(lo, hi)


def plate_exact_len(maxlen: Optional[int]) -> str:
    if not maxlen or maxlen < 1:
        maxlen = 6
    return "".join(random.choices(PLATE_CHARS, k=maxlen))


# -----------------------------
# Value generator (per column)
# -----------------------------
def gen_value(
    table: str,
    col_name: str,
    col_type: str,
    data_type: str,
    is_nullable: str,
):
    """Heuristic generator that knows about our ER schema."""
    table_l = table.lower()
    name = col_name.lower()
    maxlen = max_str_len(col_type)

    # NULL handling
    if pick_nullable(is_nullable):
        return None

    # ENUMs (safe to let MySQL enforce allowed values)
    enum_vals = parse_enum(col_type)
    if enum_vals:
        return random.choice(enum_vals)

    # ---- Specific columns tied to constraints ----
    # patient
    if table_l == "patient":
        if name == "phonenumber":
            # int(10) + CHECK(length=10, >0)
            return random.randint(1_000_000_000, 9_999_999_999)
        if name == "healthcareno":
            # 9-digit positive, but nullable
            return random.randint(100_000_000, 999_999_999)

    # emergencyContact
    if table_l == "emergencycontact" and name == "contactphoneno":
        # int(10) >=0, treat as 10-digit phone
        return random.randint(1_000_000_000, 9_999_999_999)

    # employee
    if table_l == "employee":
        if name == "pagernumber":
            return positive_int_for(col_type, min_allowed=1, max_cap=9_999_999)
        if name == "licensenumber":
            # 6-char code letters+digits
            L = 6 if maxlen is None else min(6, maxlen)
            return make_code(L, minlen=L)

    # room
    if table_l == "room":
        if name == "roomnumber":
            # int(3) >0
            return random.randint(1, 999)

    # insurance
    if table_l == "insurance":
        if name == "policynumber":
            return positive_int_for(col_type, min_allowed=1, max_cap=999_999_999)
        if name == "memberid":
            return positive_int_for(col_type, min_allowed=1, max_cap=9_999_999)
        if name == "coverageavailable":
            return round(random.uniform(0, 20_000), 2)

    # billingInvoice
    if table_l == "billinginvoice":
        if name == "invoiceid":
            # 7-digit-ish, >0
            return positive_int_for(col_type, min_allowed=1, max_cap=9_999_999)
        if name == "invoicedate":
            return random_date(date(2019, 1, 1), date(2025, 11, 1))
        if name == "subtotal":
            return round(random.uniform(0, 5000), 2)

    # medInv / medDisp
    if table_l == "medinv":
        if name == "medname":
            med = random.choice(COMMON_MEDICATIONS)
            if maxlen:
                med = med[:maxlen]
            return med
        if name == "strength":
            return random.choice(STRENGTH_CHOICES)
        if name == "cost":
            return round(random.uniform(1, 200), 2)
        if name == "amount":
            return random.randint(0, 500)
    if table_l == "meddisp":
        if name == "adminmethod":
            return random.choice(
                ["Not specified", "Oral", "IV push", "IM injection", "Topical"]
            )
        if name == "strength":
            return random.choice(STRENGTH_CHOICES)
        if name == "medname":
            med = random.choice(COMMON_MEDICATIONS)
            if maxlen:
                med = med[:maxlen]
            return med

    # invoiceAdjustment
    if table_l == "invoiceadjustment" and name == "coverageprovided":
        return round(random.uniform(0, 5000), 2)

    # ERHandoff
    if table_l == "erhandoff" and name == "hospitalname":
        val = random.choice(
                    [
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
        )
        if maxlen:
            val = val[:maxlen]
        return val

    # Generic date/time handling (if not already caught)
    if data_type == "date":
        return random_date(date(1950, 1, 1), date(2025, 11, 1))
    if data_type in ("datetime", "timestamp"):
        return random_datetime(days_back=900)
    if data_type == "time":
        return f"{random.randint(0,23):02d}:{random.randint(0,59):02d}:{random.randint(0,59):02d}"

    # ---- Name / address style fields ----
    if "email" in name:
        val = fake.unique.email()
        return val[:maxlen] if maxlen else val

    if "firstname" in name:
        val = fake.first_name()
        return val[:maxlen] if maxlen else val

    if "lastname" in name:
        val = fake.last_name()
        return val[:maxlen] if maxlen else val

    if name == "middlename":
        val = fake.first_name()
        return val[:maxlen] if maxlen else val

    if name == "membername":
        val = fake.name()
        return val[:maxlen] if maxlen else val

    if name == "companyname":
        val = random.choice(INSURANCE_COMPANIES)
        return val[:maxlen] if maxlen else val

    if "name" in name:
        val = fake.word().capitalize()
        return val[:maxlen] if maxlen else val

    if "address" in name:
        val = fake.address().replace("\n", ", ")
        return val[:maxlen] if maxlen else val

    if "city" in name:
        val = fake.city()
        return val[:maxlen] if maxlen else val

    # License / plate-like things
    if "license" in name or name.endswith("licenceno") or name.endswith("licenseno"):
        ml = maxlen
        return plate_exact_len(ml)

    # Money-ish fields
    if "amount" in name or "total" in name or "cost" in name or "price" in name:
        return round(random.uniform(0, 2000), 2)

    # Status-ish fields (if not enum)
    if "status" in name and not enum_vals:
        candidates = ["NEW", "OPEN", "PENDING", "CLOSED"]
        val = random.choice(candidates)
        return val[:maxlen] if maxlen else val

    # Generic numeric
    if data_type in ("int", "bigint", "mediumint", "smallint", "tinyint"):
        return positive_int_for(col_type)

    if data_type in ("decimal", "numeric", "float", "double"):
        return round(random.uniform(0, 9999), 2)

    # Fallback text
    if data_type in ("char", "varchar", "text", "mediumtext", "longtext"):
        val = fake.word()
        return val[:maxlen] if maxlen else val

    return None


# -----------------------------
# Insert helper
# -----------------------------
def insert_rows(conn, table: str, columns: List[str], rows: List[List]):
    if not rows:
        return 0
    placeholders = ", ".join(["%s"] * len(columns))
    cols_sql = ", ".join(f"`{c}`" for c in columns)
    base = f"INSERT INTO `{table}` ({cols_sql}) VALUES ({placeholders})"

    if UPSERT_MODE == "skip":
        sql = base + f" ON DUPLICATE KEY UPDATE `{columns[0]}`=`{columns[0]}`"
    elif UPSERT_MODE == "update":
        sets = ", ".join(f"`{c}`=VALUES(`{c}`)" for c in columns)
        sql = base + " ON DUPLICATE KEY UPDATE " + sets
    elif UPSERT_MODE == "error":
        sql = base
    else:
        raise ValueError("UPSERT_MODE must be skip|update|error")

    with conn.cursor() as cur:
        cur.executemany(sql, rows)
    conn.commit()
    return len(rows)


def get_row_count(conn, table: str) -> int:
    with conn.cursor() as cur:
        cur.execute(f"SELECT COUNT(*) FROM `{table}`")
        return cur.fetchone()[0]


def fetch_parent_tuples(conn, table: str, parent_cols: List[str]) -> List[Tuple]:
    cols_sql = ", ".join(f"`{c}`" for c in parent_cols)
    with conn.cursor() as cur:
        cur.execute(f"SELECT {cols_sql} FROM `{table}`")
        return cur.fetchall()


# -----------------------------
# Main fill logic
# -----------------------------
def main():
    print("Connecting & inspecting schema...")
    conn = connect()
    schema = conn.database

    try:
        tables = get_tables(conn)
        fks_by_table = get_foreign_keys(conn, schema)
        order = topo_order(tables, fks_by_table)

        print("Order (parents → children):", " -> ".join(order))

        # cache metadata
        col_meta: Dict[str, List[Tuple]] = {}
        pk_map: Dict[str, set] = {}
        uniq_map: Dict[str, set] = {}
        autoinc_cols: Dict[str, set] = {}

        for t in tables:
            cols = get_columns(conn, schema, t)
            col_meta[t] = cols
            pk_map[t] = set(get_pk(conn, schema, t))
            uniq_map[t] = set(get_unique_cols(conn, schema, t))
            autoinc_cols[t] = {c[0] for c in cols if "auto_increment" in (c[5] or "").lower()}

        # Turn off FK checks during bulk insert (we still respect FK values)
        with conn.cursor() as cur:
            cur.execute("SET FOREIGN_KEY_CHECKS=0;")

        total_new = 0

        for t in order:
            target = ROW_TARGETS.get(t.lower(), 80)
            existing = get_row_count(conn, t)
            to_make = max(0, target - existing)

            if to_make == 0:
                print(f"- {t}: already has {existing} rows (target {target})")
                continue

            print(f"• {t}: generating {to_make} new rows (had {existing}, target {target})")

            cols = col_meta[t]
            insert_cols: List[str] = []

            for cname, ctype, dtype, isnull, ckey, extra in cols:
                if cname in autoinc_cols[t]:
                    continue
                insert_cols.append(cname)

            # Pre-fetch parent tuples for FK groups (including composite FKs)
            fk_groups = fks_by_table.get(t, [])
            group_parent_rows: List[List[Tuple]] = []
            for g in fk_groups:
                parent_rows = fetch_parent_tuples(conn, g["parent_table"], g["parent_cols"])
                group_parent_rows.append(parent_rows)

            rows: List[List] = []

            for _ in range(to_make):
                # First, decide FK values for this row
                child_fk_values: Dict[str, object] = {}
                for g, parent_rows in zip(fk_groups, group_parent_rows):
                    if not parent_rows:
                        continue  # no parents yet; will likely break FK but nothing else we can do
                    tup = random.choice(parent_rows)
                    for child_col, val in zip(g["child_cols"], tup):
                        child_fk_values[child_col] = val

                # Now fill each non-autoinc column
                record: List[object] = []
                for cname, ctype, dtype, isnull, ckey, extra in cols:
                    if cname in autoinc_cols[t]:
                        continue

                    # 1) Foreign key value chosen above
                    if cname in child_fk_values:
                        val = child_fk_values[cname]
                        # Trim if string too long
                        if isinstance(val, str):
                            ml = max_str_len(ctype)
                            if ml is not None and len(val) > ml:
                                val = val[:ml]
                        record.append(val)
                        continue

                    # 2) PK non-autoinc (when not a FK)
                    if cname in pk_map.get(t, set()):
                        if dtype in ("int", "bigint", "mediumint", "smallint", "tinyint"):
                            val = positive_int_for(ctype, min_allowed=1)
                        else:
                            ml = max_str_len(ctype) or 12
                            val = make_code(ml)
                        record.append(val)
                        continue

                    # 3) UNIQUE columns fall back to generator; if we collide PK/UNIQUE,
                    #    ON DUP KEY UPDATE will silently merge, which is fine for test data.
                    val = gen_value(t, cname, ctype, dtype, isnull)
                    if isinstance(val, str):
                        ml = max_str_len(ctype)
                        if ml is not None and len(val) > ml:
                            val = val[:ml]
                    record.append(val)

                rows.append(record)

            try:
                n = insert_rows(conn, t, insert_cols, rows)
                total_new += n
                print(f"  ✓ {t}: inserted {n} rows")
            except Exception as e:
                print(f"  ❌ FAILED at table {t}: {e}")
                raise

        with conn.cursor() as cur:
            cur.execute("SET FOREIGN_KEY_CHECKS=1;")

        print(f"\nDone. Inserted ~{total_new} new rows across tables.")

    except Exception as e:
        print("ERROR during autofill:", e)
        sys.exit(1)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
