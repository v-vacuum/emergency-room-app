# er_autofill.py
import os, random, re, sys
from datetime import datetime, timedelta, date
from collections import defaultdict
from typing import Dict, List, Tuple, Optional
from dotenv import load_dotenv
import mysql.connector
from faker import Faker
import string

fake = Faker()
random.seed(42)

# ======================
# CONFIG: per-table row targets (adjust to your liking)
# If a table is missing here, a generic default of 80 is used.
# ======================
ROW_TARGETS = {
    "patient": 60,
    "employee": 25,
    "encounter": 150,
    "room": 150,  # added room table
    "ambulance": 20,
    "insurance": 60,
    "billinginvoice": 120,
    "invoiceadjustment": 60,
    "emergencycontact": 80,
    "erhandoff": 80,
    "generates": 120,
    "medinv": 60,
    "meddisp": 25,  # limited to employee count
    "prescribedbydoc": 120,
    "resultsin": 120,
    "treatedbydoc": 120,
    "triagedbynurse": 120,
    "delivers": 60,
}

UPSERT_MODE = "update"  # "skip" | "update" | "error"
NULL_RATE = 0.05        # ~5% chance to leave nullable columns as NULL
ROOM_CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"

# ----------- connection ----------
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

# ----------- schema helpers ----------
def get_tables(conn) -> List[str]:
    with conn.cursor() as cur:
        cur.execute("SHOW TABLES;")
        return [r[0] for r in cur.fetchall()]

def room_code(maxlen: int | None) -> str:
    # Make a short, hospital-style room code that fits exactly.
    # e.g., "A123", "B12", "305", "7"
    if maxlen is None:
        maxlen = 4
    if maxlen >= 4:
        # Letter + 3 digits (e.g., A123)
        return random.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ") + f"{random.randint(0,999):03d}"
    if maxlen == 3:
        # 3 digits (e.g., 305)
        return f"{random.randint(0,999):03d}"
    if maxlen == 2:
        # 2 digits
        return f"{random.randint(0,99):02d}"
    # maxlen == 1
    return str(random.randint(0,9))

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

def get_foreign_keys(conn, schema: str) -> Dict[str, List[Tuple[str,str,str]]]:
    """
    returns: { child_table: [(child_col, parent_table, parent_col), ...] }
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
        for t, col, pt, pc in cur.fetchall():
            fks[t].append((col, pt, pc))
    return dict(fks)

def topo_order(tables: List[str], fks: Dict[str, List[Tuple[str,str,str]]]) -> List[str]:
    deps = {t: set() for t in tables}
    for child, edges in fks.items():
        for _, parent_table, _ in edges:
            deps.setdefault(child, set()).add(parent_table)

    visited, temp, order = set(), set(), []
    def visit(t):
        if t in visited: return
        if t in temp:    return  # cycle guard
        temp.add(t)
        for p in deps.get(t, []):
            if p in deps:
                visit(p)
        temp.remove(t)
        visited.add(t)
        order.append(t)

    for t in tables:
        visit(t)

    # ensure all present
    for t in tables:
        if t not in order:
            order.append(t)
    return order

# ----------- data helpers ----------
def random_date(start: date, end: date) -> date:
    delta = (end - start).days
    return start + timedelta(days=random.randint(0, max(delta, 0)))

def random_datetime(days_back=365):
    d = datetime.now() - timedelta(days=random.randint(0, days_back))
    # add a random time during the day
    return d.replace(hour=random.randint(0,23), minute=random.randint(0,59), second=random.randint(0,59), microsecond=0)

def parse_enum(column_type: str) -> Optional[List[str]]:
    # column_type looks like: enum('A','B','C')
    if column_type.startswith("enum("):
        items = re.findall(r"'(.*?)'", column_type)
        return items
    return None



def make_code(maxlen: int, minlen: int = 4) -> str:
    # A-Z / 0-9 code that fits the column
    L = max(minlen, min(maxlen, 24))  # keep reasonable length
    alphabet = string.ascii_uppercase + string.digits
    return "".join(random.choices(alphabet, k=L))

def pick_nullable(is_nullable: str) -> bool:
    return (is_nullable.upper() == "YES") and (random.random() < NULL_RATE)

def fetch_existing_keys(conn, table: str, col: str, limit: int = 100000) -> List:
    with conn.cursor() as cur:
        cur.execute(f"SELECT `{col}` FROM `{table}` LIMIT {limit}")
        return [r[0] for r in cur.fetchall()]

def get_row_count(conn, table: str) -> int:
    with conn.cursor() as cur:
        cur.execute(f"SELECT COUNT(*) FROM `{table}`")
        return cur.fetchone()[0]

def plate_code(maxlen: int | None) -> str:
    """
    Make a license/plate-like code that fits the column.
    Examples: 'ABC123', 'AB1234', 'A1B2C3'
    """
    if maxlen is None:
        maxlen = 7  # safe default
    alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
    # Common plate lengths are 6–7; if your column is shorter, we still fit.
    length = max(3, min(maxlen, 8))
    return "".join(random.choices(alphabet, k=length))


def phone_clean(maxlen: int | None):
    # get a phone from Faker, keep digits only, then trim to fit
    raw = fake.phone_number()
    digits = "".join(ch for ch in raw if ch.isdigit())
    if not digits:
        digits = "".join(str(random.randint(0,9)) for _ in range(10))
    if maxlen is not None:
        digits = digits[:maxlen]
    return digits if digits else None

def int_bounds(column_type: str):
    """
    Return (min_val, max_val) for MySQL integer types based on column_type,
    e.g., 'int(11) unsigned', 'smallint', 'bigint', etc.
    """
    t = column_type.lower()
    unsigned = "unsigned" in t

    if t.startswith("tinyint"):
        return (0, 255) if unsigned else (-128, 127)
    if t.startswith("smallint"):
        return (0, 65535) if unsigned else (-32768, 32767)
    if t.startswith("mediumint"):
        return (0, 16777215) if unsigned else (-8388608, 8388607)
    if t.startswith("int"):
        return (0, 4294967295) if unsigned else (-2147483648, 2147483647)
    if t.startswith("bigint"):
        # Python can hold it; MySQL BIGINT UNSIGNED max below:
        return (0, 18446744073709551615) if unsigned else (-9223372036854775808, 9223372036854775807)

    # default if unknown
    return (-2147483648, 2147483647)

def bounded_int_for(col_type: str, low_bias: int = 0) -> int:
    lo, hi = int_bounds(col_type)
    # keep within safe range and avoid edge overflows
    lo2 = lo + min(1000, max(0, (hi - lo)//1000))
    hi2 = hi - min(1000, max(0, (hi - lo)//1000))
    if lo2 >= hi2:  # very tight type like tinyint
        lo2, hi2 = lo, hi
    return random.randint(lo2, hi2)



# Heuristic generator based on column name + type
def gen_value(col_name: str, col_type: str, data_type: str, is_nullable: str):
    # nullable?
    if pick_nullable(is_nullable):
        return None

    # enum first (already type-safe)
    enum_vals = parse_enum(col_type)
    if enum_vals:
        return random.choice(enum_vals)

    name = col_name.lower()
    maxlen = max_str_len(col_type)

    def trim(val):
        if isinstance(val, str):
            return val[:maxlen] if maxlen is not None else val
        return val

    def positive_int_for(col_type: str, min_allowed: int = 1) -> int:
        lo, hi = int_bounds(col_type)  # you already have int_bounds(...)
        lo = max(lo, min_allowed)
        if lo > hi:
            lo, hi = min_allowed, max(min_allowed, hi)
        return random.randint(lo, hi)


    # ---------- DATES & TIMES (handle BEFORE any name-based rules) ----------
    # Any column typed as date/datetime/timestamp/time OR whose name clearly
    # indicates a date (e.g., invoiceDate, ...Date, dob).
    if data_type == "date" or "date" in name or name.endswith("dob"):
        # recent realistic window; tweak if you like
        return random_date(date(2019, 1, 1), date(2025, 11, 1))
    if data_type in ("datetime", "timestamp"):
        return random_datetime(days_back=900)
    if data_type == "time":
        return f"{random.randint(0,23):02d}:{random.randint(0,59):02d}:{random.randint(0,59):02d}"

    # ---------- PHONE ----------
    # ---------- PHONE ----------
    if "phone" in name or "tel" in name:
        if data_type in ("int","bigint","mediumint","smallint","tinyint"):
            # Special case: patient.phoneNumber needs exactly 10 digits
            if "phonenumber" in name.lower() or "phone_number" in name.lower():
                # Generate 10-digit number (CHAR_LENGTH check requires exactly 10 digits)
                return random.randint(1000000000, 9999999999)
            # Other phone fields: respect CHECK (phone > 0) and bounds
            return positive_int_for(col_type, min_allowed=1)
        # varchar phone: keep digits-only & trim
        ml = max_str_len(col_type)
        raw = fake.phone_number()
        digits = "".join(ch for ch in raw if ch.isdigit()) or "".join(str(random.randint(0,9)) for _ in range(10))
        return digits[:ml] if ml is not None else digits


    # ---------- ROOM ----------
    if "room" in name:
        ml = max_str_len(col_type) or 1
        if ml == 1:  # CHAR(1) etc.
            return random.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")
        if ml == 2:
            return f"{random.randint(0,99):02d}"
        if ml == 3:
            return f"{random.randint(0,999):03d}"
        return random.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ") + f"{random.randint(0,999):03d}"

    # ---------- EMAIL / NAMES / ADDRESS-LIKE ----------
    if "email" in name:
        return trim(fake.unique.email())
    if "first" in name and "name" in name:
        return trim(fake.first_name())
    if ("last" in name or "surname" in name) and "name" in name:
        return trim(fake.last_name())
    if name == "name" or name.endswith("_name"):
        return trim(fake.word().capitalize())
    if "full" in name and "name" in name:
        return trim(fake.name())
    if "address" in name:
        return trim(fake.address().replace("\n", ", "))
    if "city" in name:
        return trim(fake.city())
    if "state" in name or "province" in name:
        return trim(fake.state())
    if "zip" in name or "postal" in name:
        return trim(fake.postcode())

    # ---------- LICENSE/PLATE ----------
    if ("license" in name) or name.endswith("licenceno") or name.endswith("licenseno") or name.endswith("licence"):
        if data_type in ("int", "bigint", "mediumint", "smallint", "tinyint"):
            return bounded_int_for(col_type)
        # text license: exact length plate
        ml = max_str_len(col_type)
        from string import ascii_uppercase, digits
        alphabet = ascii_uppercase + digits
        L = 6 if (ml is None or ml < 1) else ml
        return "".join(random.choices(alphabet, k=L))

    # ---------- INVOICE (guarded so it NEVER runs on date/datetime/time) ----------
    if "invoice" in name and "id" not in name and data_type not in ("date", "datetime", "timestamp", "time"):
        return trim(f"INV-{fake.unique.bothify('########')}")

    # ---------- MONEY / QTY / STATUS / NOTES ----------
    if "amount" in name or "total" in name or "cost" in name or "price" in name:
        return round(random.uniform(20, 2000), 2)
    if "qty" in name or "quantity" in name or "count" in name:
        return random.randint(1, 10)
    if "status" in name:
        return trim(random.choice(["NEW","OPEN","PENDING","CLOSED","PAID","CANCELLED"]))
    if "notes" in name or "comment" in name or "desc" in name:
        return trim(fake.sentence(nb_words=10))

    # ---------- NUMERIC TYPES ----------
    if data_type in ("int", "bigint", "mediumint", "smallint", "tinyint"):
        return bounded_int_for(col_type)
    if data_type in ("decimal", "numeric", "float", "double"):
        return round(random.uniform(0, 9999), 2)

    # ---------- GENERIC TEXT ----------
    if data_type in ("char", "varchar", "text", "mediumtext", "longtext"):
        return trim(fake.word())

    if name.endswith("dob") or name == "dob":
        # Generate realistic birth dates (1-100 years old)
        return random_date(date(1924, 1, 1), date(2024, 1, 1))

    return None


# ----------- insert ----------
def insert_rows(conn, table: str, columns: List[str], rows: List[List]):
    if not rows: return 0
    placeholders = ", ".join(["%s"] * len(columns))
    cols_sql = ", ".join(f"`{c}`" for c in columns)
    base = f"INSERT INTO `{table}` ({cols_sql}) VALUES ({placeholders})"
    if UPSERT_MODE == "skip":
        # no-op update on first column (safe fallback)
        sql = base + f" ON DUPLICATE KEY UPDATE `{columns[0]}`=`{columns[0]}`"
    elif UPSERT_MODE == "update":
        # update non-key columns
        # keys defined separately if needed; here simple approach updates all on dup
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

def max_str_len(column_type: str):
    """Return length for CHAR/VARCHAR columns, else None."""
    m = re.match(r"^(?:var)?char\((\d+)\)", column_type.strip(), re.IGNORECASE)
    return int(m.group(1)) if m else None

def make_code(maxlen: int, minlen: int = 4) -> str:
    """A–Z/0–9 code that fits the column length."""
    L = max(minlen, min(maxlen, 24))
    alphabet = string.ascii_uppercase + string.digits
    return "".join(random.choices(alphabet, k=L))

PLATE_CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"

def plate_exact_len(maxlen: int | None) -> str:
    if not maxlen or maxlen < 1:
        maxlen = 6
    return "".join(random.choices(PLATE_CHARS, k=maxlen))



# ----------- main fill logic ----------
def main():
    print("Connecting & inspecting schema...")
    conn = connect()
    schema = conn.database
    try:
        tables = get_tables(conn)
        fks = get_foreign_keys(conn, schema)
        order = topo_order(tables, fks)
        print("Order (parents → children):", " -> ".join(order))

        # cache column meta
        col_meta = {}
        autoinc_cols = {}
        pk_map = {}
        uniq_map = {}
        for t in tables:
            cols = get_columns(conn, schema, t)
            col_meta[t] = cols
            pk_map[t] = set(get_pk(conn, schema, t))
            uniq_map[t] = set(get_unique_cols(conn, schema, t))
            autoinc_cols[t] = {c[0] for c in cols if "auto_increment" in (c[5] or "").lower()}

        # collect parent key values to use for children
        parent_key_values: Dict[Tuple[str, str], List] = {}

        # disable fk checks for bulk insert (we still order parents first)
        with conn.cursor() as cur:
            cur.execute("SET FOREIGN_KEY_CHECKS=0;")

        total_new = 0
        for t in order:
            target = ROW_TARGETS.get(t, 80)
            existing = get_row_count(conn, t)
            to_make = max(0, target - existing)

            if to_make == 0:
                print(f"- {t}: already has {existing} rows (target {target})")
                # cache PKs for children (from DB)
                for pkc in pk_map.get(t, []):
                    parent_key_values[(t, pkc)] = fetch_existing_keys(conn, t, pkc)
                continue

            print(f"• {t}: generating {to_make} new rows (had {existing}, target {target})")

            cols = col_meta[t]
            insert_cols: List[str] = []
            fk_info = {col: (pt, pc) for (col, pt, pc) in fks.get(t, [])}

            for cname, ctype, dtype, isnull, ckey, extra in cols:
                if cname in autoinc_cols[t]:
                    continue
                insert_cols.append(cname)

            # prefetch parent key pools for FKs
            fk_parent_pools: Dict[str, List] = {}
            for child_col, (pt, pc) in fk_info.items():
                key = (pt, pc)
                if key not in parent_key_values or not parent_key_values[key]:
                    parent_key_values[key] = fetch_existing_keys(conn, pt, pc)
                fk_parent_pools[child_col] = parent_key_values[key]

            # --- admittedroom.roomNumber (CHAR(1) PK) special-case setup ---
            is_admittedroom = (t == "admittedroom")
            room_pk_char1 = False
            room_pk_name = "roomNumber"
            available_room_ids: List[str] = []

            if is_admittedroom:
                for cname, ctype, dtype, isnull, ckey, extra in cols:
                    if cname.lower() == room_pk_name.lower():
                        ml = max_str_len(ctype) or 1
                        room_pk_char1 = (ckey == "PRI" and dtype in ("char", "varchar") and ml == 1)
                        break
                if room_pk_char1:
                    existing_ids = set(fetch_existing_keys(conn, t, room_pk_name))
                    available_room_ids = [ch for ch in ROOM_CHARS if ch not in existing_ids]
                    if to_make > len(available_room_ids):
                        print(f"  (note) admittedroom target reduced from {to_make} to {len(available_room_ids)} "
                              f"because roomNumber CHAR(1) has only {len(available_room_ids)} unused values.")
                        to_make = len(available_room_ids)

            # generate rows
            rows: List[List] = []
            for _ in range(to_make):
                record = []
                for cname, ctype, dtype, isnull, ckey, extra in cols:
                    if cname in autoinc_cols[t]:
                        continue

                    nm = cname.lower()

                    # 1) FK parent value first
                    if cname in fk_parent_pools and fk_parent_pools[cname]:
                        val = random.choice(fk_parent_pools[cname])
                        # seatbelt trim (applies to any string)
                        if isinstance(val, str):
                            ml = max_str_len(ctype)
                            if ml is not None and len(val) > ml:
                                val = val[:ml]
                        record.append(val)
                        continue

                    # 2) SPECIAL: admittedroom.roomNumber CHAR(1) PK
                    if is_admittedroom and room_pk_char1 and nm == "roomnumber":
                        val = available_room_ids.pop(0) if available_room_ids else random.choice(ROOM_CHARS)
                        record.append(val)  # exactly 1 char
                        continue

                    # 3) LICENSE FIELDS — handle BEFORE UNIQUE/PK so nothing appends a suffix
                    if ("license" in nm) or nm.endswith("licenceno") or nm.endswith("licenseno") or nm.endswith("licence"):
                        if dtype in ("int","bigint","mediumint","smallint","tinyint"):
                            val = bounded_int_for(ctype)
                        else:
                            val = plate_exact_len(max_str_len(ctype))
                        # no suffixes; just trim to be extra safe
                        if isinstance(val, str):
                            ml = max_str_len(ctype)
                            if ml is not None and len(val) > ml:
                                val = val[:ml]
                        record.append(val)
                        continue

                    # 4) UNIQUE columns (only add suffix if there’s ROOM and not a license-like name)
                    if cname in uniq_map.get(t, set()):
                        val = gen_value(cname, ctype, dtype, isnull)
                        if isinstance(val, str):
                            ml = max_str_len(ctype)
                            if ml is not None and len(val) > ml:
                                val = val[:ml]
                        record.append(val)
                        continue

                    # 5) PK non-autoinc
                    if cname in pk_map.get(t, set()) and cname not in autoinc_cols[t]:
                        if dtype in ("int","bigint","mediumint","smallint","tinyint"):
                            val = bounded_int_for(ctype)
                        else:
                            ml = max_str_len(ctype) or 12
                            val = make_code(ml)
                        if isinstance(val, str):
                            ml = max_str_len(ctype)
                            if ml is not None and len(val) > ml:
                                val = val[:ml]
                        record.append(val)
                        continue

                    # 6) Regular column
                    val = gen_value(cname, ctype, dtype, isnull)
                    if isinstance(val, str):
                        ml = max_str_len(ctype)
                        if ml is not None and len(val) > ml:
                            val = val[:ml]
                    record.append(val)

                rows.append(record)


            # insert batch
            n = insert_rows(conn, t, insert_cols, rows)
            total_new += n

            # refresh parent key caches for children
            for pkc in pk_map.get(t, []):
                parent_key_values[(t, pkc)] = fetch_existing_keys(conn, t, pkc)

        with conn.cursor() as cur:
            cur.execute("SET FOREIGN_KEY_CHECKS=1;")

        print(f"\nDone. Inserted ~{total_new} new rows across tables.")

    except Exception as e:
        print("ERROR:", e)
        sys.exit(1)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
