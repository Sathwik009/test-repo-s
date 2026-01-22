#!/bin/bash
# Update alembic_version to point to the new squashed migration
# This script should be run AFTER the database has all tables created

set -e

echo "Updating alembic_version table to new squashed migration..."

# Source environment variables if needed
if [ -f .env ]; then
    source .env
fi

# Use the migration database connection
cd "$(dirname "$0")"
source venv/bin/activate

# Update the alembic_version table
python3 << 'EOF'
from sqlalchemy import create_engine, text
import os

# Get database URL from environment or use default
db_url = os.getenv('DATABASE_URL', 'oracle+oracledb://dcim:dcim123@localhost:1521/?service_name=FREEPDB1')

engine = create_engine(db_url)

with engine.connect() as conn:
    # Check current version
    result = conn.execute(text("SELECT version_num FROM dcim.alembic_version"))
    current = result.fetchone()
    
    if current:
        print(f"Current migration version: {current[0]}")
        
        # Update to new squashed migration
        conn.execute(text("UPDATE dcim.alembic_version SET version_num = '001_initial_schema'"))
        conn.commit()
        print("✅ Updated to: 001_initial_schema")
    else:
        # Insert new version if table is empty
        conn.execute(text("INSERT INTO dcim.alembic_version (version_num) VALUES ('001_initial_schema')"))
        conn.commit()
        print("✅ Inserted new version: 001_initial_schema")

print("\n✅ Migration squash complete!")
print("Old migrations backed up to: alembic/versions_backup/")
EOF

echo ""
echo "Migration version updated successfully!"
