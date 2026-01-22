#!/usr/bin/env python3
import os
import sys
from sqlalchemy import create_engine, text

def main():
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        print("Error: DATABASE_URL not set")
        sys.exit(1)
        
    engine = create_engine(db_url)
    
    with engine.connect() as conn:
        print("Listing tables in DCIM schema:")
        try:
            # Query for all tables owned by the current user (case insensitive usually works better with user_tables)
            result = conn.execute(text("SELECT table_name FROM user_tables ORDER BY table_name"))
            tables = [row[0] for row in result.fetchall()]
            for table in tables:
                print(f"  - {table}")
        except Exception as e:
            print(f"Error listing tables: {e}")

if __name__ == "__main__":
    main()
