import os, csv, sys
from pathlib import Path
from typing import Dict, List, Tuple
from dotenv import load_dotenv
import mysql.connector

# === config ===
SCHEMA = os.getenv("MYSQL_DB", "er")  # will be overwritten after load_dotenv()
DATA_DIR = Path("data")               # CSV folder
UPSERT_MODE = "update"                # "skip" | "update" | "error"

def connect():
    load_dotenv()
    host = os.getenv("MYSQL_HOST", "127.0.0.1")
    port = int(os.getenv("MYSQL_PORT", "3306"))
    db   = os.getenv("MYSQL_DB", "er")
    user = os.getenv("MYSQL_USER", "root")
    pwd  = os.getenv("MYSQL_PASSWORD", "")
    global SCHEMA
    SCHEMA = db
    return mysql.connector.connect(
        host=host, port=port, database=db, user=user, password=pwd,
        auth_plugin="mysql_native_password",
    )

def fetch_tables(conn) -> List[str]:
    with conn.cursor() as cur:
        cur.execute("SHOW TABLES;")
        return [row[0] for row in cur.fetchall()]

def fetch_columns(conn, table: str):
    sql = """
    SELECT COLUMN_NAME, DATA_TYPE, IS_NULLABLE, COLUMN_KEY, EXTRA
    FROM INFORMATION_SCHEMA.COLUMNS
    WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s
    ORDER BY ORDINAL_POSITION;
    """
    with conn.cursor() as cur:
        cur.execute(sql, (SCHEMA, table))
        # returns list of dict-like tuples
        return cur.fetchall()

def fetch_fks(conn) -> Dict[str, List[Tuple[str,str]]]:
    """
    returns: { child_table: [(child_col, referenced_table)] }
    """
    sql = """
    SELECT TABLE_NAME, COLUMN_NAME, REFERENCED_TABLE_NAME
    FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE
    WHERE TABLE_SCHEMA=%s AND REFERENCED_TABLE_NAME IS NOT NULL
    ORDER BY TABLE_NAME, ORDINAL_POSITION;
    """
    fks = {}
    with conn.cursor() as cur:
        cur.execute(sql, (SCHEMA,))
        for t, col, ref_t in cur.fetchall():
            fks.setdefault(t, []).append((col, ref_t))
    return fks

def topo_sort_tables(all_tables: List[str], fks: Dict[str, List[Tuple[str,str]]]) -> List[str]:
    """
    Parent tables (no incoming FK deps) come first.
    """
    graph = {t: set() for t in all_tables}  # t -> set of parents it depends on
    for child, edges in fks.items():
        for _, parent in edges:
            graph.setdefault(child, set()).add(parent)

    temp, perm, order = set(), set(), []

    def visit(t):
        if t in perm: return
        if t in temp:
            # cycle (rare). put it late; FK checks will be disabled when inserting children
            return
        temp.add(t)
        for p in graph.get(t, []):
            if p in graph:
                visit(p)
        temp.remove(t)
        perm.add(t)
        order.append(t)

    for t in all_tables:
        visit(t)

    # ensure all tables are present exactly once
    seen = set(order)
    for t in all_tables:
        if t not in seen:
            order.append(t)
    return order

def ensure_csv_templates(conn, table: str, cols_meta):
    """
    Create data/<table>.csv with headers if it doesn't exist.
    Omit AUTO_INCREMENT columns from the CSV (DB will generate them).
    """
    DATA_DIR.mkdir(exist_ok=True)
    path = DATA_DIR / f"{table}.csv"
    # columns to include:
    headers = [c[0] for c in cols_meta if "auto_increment" not in (c[4] or "").lower()]
    if not path.exists():
        with path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(headers)
        print(f"• created template: {path}  (add rows and re-run to load)")
    return path, headers

def load_csv_rows(path: Path, headers: List[str]) -> List[List[str]]:
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as f:
        rdr = csv.DictReader(f)
        if rdr.fieldnames is None:
            return []
        missing = [h for h in headers if h not in rdr.fieldnames]
        if missing:
            raise ValueError(f"{path} is missing columns: {missing}\n"
                             f"Present: {rdr.fieldnames}\nExpected: {headers}")
        rows = []
        for r in rdr:
            # maintain header order; empty strings -> None
            rows.append([ (r.get(h) or None) for h in headers ])
        return rows

def insert_rows(conn, table: str, headers: List[str], rows: List[List[str]]):
    if not rows:
        return 0
    placeholders = ", ".join(["%s"] * len(headers))
    cols_sql     = ", ".join(f"`{c}`" for c in headers)
    base = f"INSERT INTO `{table}` ({cols_sql}) VALUES ({placeholders})"

    # get key columns for upsert decision
    key_cols = primary_or_unique(conn, table)
    if UPSERT_MODE == "skip":
        sql = base + " ON DUPLICATE KEY UPDATE " + ", ".join(f"`{k}`=`{k}`" for k in key_cols or headers[:1])
    elif UPSERT_MODE == "update":
        nonkeys = [c for c in headers if c not in (key_cols or [])]
        if not nonkeys:  # if no nonkeys, make it a no-op
            nonkeys = headers[:1]
        sql = base + " ON DUPLICATE KEY UPDATE " + ", ".join(f"`{c}`=VALUES(`{c}`)" for c in nonkeys)
    elif UPSERT_MODE == "error":
        sql = base
    else:
        raise ValueError("UPSERT_MODE must be 'skip' | 'update' | 'error'")

    with conn.cursor() as cur:
        cur.executemany(sql, rows)
    conn.commit()
    return len(rows)

def primary_or_unique(conn, table: str) -> List[str]:
    sql = """
    SELECT COLUMN_NAME
    FROM INFORMATION_SCHEMA.COLUMNS
    WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s AND (COLUMN_KEY='PRI' OR COLUMN_KEY='UNI')
    ORDER BY ORDINAL_POSITION;
    """
    with conn.cursor() as cur:
        cur.execute(sql, (SCHEMA, table))
        return [r[0] for r in cur.fetchall()]

def main():
    print("Connecting...")
    conn = connect()
    try:
        tables = fetch_tables(conn)
        fks = fetch_fks(conn)
        order = topo_sort_tables(tables, fks)

        print(f"Schema: {SCHEMA}")
        print("Insert order (parents → children):", " -> ".join(order))

        # 1) create CSV templates if missing
        meta_cache = {}
        for t in order:
            cols_meta = fetch_columns(conn, t)
            meta_cache[t] = cols_meta
            ensure_csv_templates(conn, t, cols_meta)

        # 2) load from CSVs and insert
        inserted_total = 0
        print("\nLoading data from CSVs (put files in ./data/<table>.csv)...\n")
        # disable FK checks during bulk insert (safe because we ordered parents first)
        with conn.cursor() as cur:
            cur.execute("SET FOREIGN_KEY_CHECKS=0;")

        for t in order:
            cols_meta = meta_cache[t]
            path, headers = ensure_csv_templates(conn, t, cols_meta)
            rows = load_csv_rows(path, headers)
            if rows:
                n = insert_rows(conn, t, headers, rows)
                inserted_total += n
                print(f"✓ {t}: inserted/updated {n} row(s)")
            else:
                print(f"- {t}: no rows found (edit {path} to add data)")

        with conn.cursor() as cur:
            cur.execute("SET FOREIGN_KEY_CHECKS=1;")
        print(f"\nDone. Total rows processed: {inserted_total}")

    except Exception as e:
        print("ERROR:", e)
        sys.exit(1)
    finally:
        conn.close()

if __name__ == "__main__":
    main()
