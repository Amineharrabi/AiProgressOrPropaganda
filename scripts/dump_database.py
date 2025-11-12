import os
import sys
from datetime import datetime

# Ensure 'src' is importable when running this script directly
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(CURRENT_DIR)
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.database.connection import DatabaseManager


def dump_table_to_csv(db: DatabaseManager, table: str, output_dir: str) -> str:
    df = db.execute_query(f"SELECT * FROM {table}")
    if df.empty:
        return ""
    path = os.path.join(output_dir, f"{table}.csv")
    df.to_csv(path, index=False)
    return path


def dump_table_to_txt(db: DatabaseManager, table: str, output_dir: str) -> str:
    df = db.execute_query(f"SELECT * FROM {table}")
    path = os.path.join(output_dir, f"{table}.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"# Dump of {table} ({len(df)} rows)\n")
        if df.empty:
            f.write("# [empty]\n")
            return path
        f.write("\t".join(map(str, df.columns)) + "\n")
        for _, row in df.iterrows():
            f.write("\t".join(map(lambda v: "" if v is None else str(v), row.values)) + "\n")
    return path


def main():
    # Use the main production DuckDB by default
    db = DatabaseManager(db_path="data/ai_hype_detector.duckdb")

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    base_output_dir = os.path.join("exports", f"dump_{timestamp}")
    os.makedirs(base_output_dir, exist_ok=True)

    # Discover tables dynamically
    tables_df = db.execute_query(
        "SELECT table_name FROM information_schema.tables WHERE table_schema = 'main' ORDER BY table_name"
    )
    tables = tables_df["table_name"].tolist()

    csv_dir = os.path.join(base_output_dir, "csv")
    txt_dir = os.path.join(base_output_dir, "txt")
    os.makedirs(csv_dir, exist_ok=True)
    os.makedirs(txt_dir, exist_ok=True)

    print(f"Dumping {len(tables)} tables from {db.db_path} into {base_output_dir}")

    for table in tables:
        try:
            csv_path = dump_table_to_csv(db, table, csv_dir)
            txt_path = dump_table_to_txt(db, table, txt_dir)
            print(f"- {table}:")
            if csv_path:
                print(f"    CSV: {csv_path}")
            if txt_path:
                print(f"    TXT: {txt_path}")
        except Exception as e:
            print(f"! Failed to dump {table}: {e}")

    print("Done.")


if __name__ == "__main__":
    main()