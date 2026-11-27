"""Load demo data. Usage: python seed_db.py [--reset]
--reset drops every table first (this deletes all data, including the audit log)."""
import sys
from app.schema import drop_all
from app.seed import seed

if __name__ == "__main__":
    if "--reset" in sys.argv:
        drop_all()
        print("All tables dropped.")
    print("Seeded demo data." if seed() else "Database already contains data; nothing to do (use --reset to start over).")
