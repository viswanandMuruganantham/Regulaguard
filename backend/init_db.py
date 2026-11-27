"""Create tables (safe to run repeatedly). Usage: python init_db.py"""
from app.schema import create_schema
from app.db import IS_PG, SQLITE_PATH

if __name__ == "__main__":
    create_schema()
    print("Schema ready on", "Postgres (DATABASE_URL)" if IS_PG else SQLITE_PATH)
