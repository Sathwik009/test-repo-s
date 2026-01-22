from __future__ import annotations

import os
import sys
from logging.config import fileConfig

from sqlalchemy import engine_from_config, pool
from alembic import context

# Add parent folder to path for oracle_helpers import
# Add backend path to sys.path to import models
# Go up from alembic/ -> dcim_alembic_db_migration/ -> dcim-repo/ -> dcim_backend_fastapi/
alembic_migration_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # dcim_alembic_db_migration/
repo_root = os.path.dirname(alembic_migration_root)  # dcim-repo/
backend_path = os.path.join(repo_root, "dcim_backend_fastapi")

# Add dcim_alembic_db_migration to path for oracle_helpers import
sys.path.insert(0, alembic_migration_root)
sys.path.insert(0, backend_path)

from app.db.base import Base  # Import Base class from backend
from app.models import entity_models # Import models so they are registered

# Import schema helper
sys.path.insert(0, alembic_migration_root)
from oracle_helpers import SCHEMA

target_metadata = Base.metadata

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Get DB URL from environment
db_url = os.getenv("DATABASE_URL")
if not db_url:
    raise RuntimeError("DATABASE_URL environment variable is not set")

config.set_main_option("sqlalchemy.url", db_url)


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""

    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        version_num_length=128,
    )

    with context.begin_transaction():
        context.run_migrations()


def _ensure_alembic_version_table(connection) -> None:
    """Ensure alembic_version table exists with correct column size (VARCHAR2(128))."""
    from sqlalchemy import text
    
    schema_upper = SCHEMA.upper()
    
    # Check if table exists
    result = connection.execute(text(f"""
        SELECT COUNT(*) FROM all_tables 
        WHERE owner = '{schema_upper}' AND table_name = 'ALEMBIC_VERSION'
    """))
    table_exists = result.scalar() > 0
    
    if not table_exists:
        # Create table with correct column size BEFORE Alembic does
        print("[env.py] Creating alembic_version table with VARCHAR2(128)...")
        connection.execute(text(f"""
            CREATE TABLE {SCHEMA}.alembic_version (
                version_num VARCHAR2(128) NOT NULL,
                CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
            )
        """))
        connection.commit()
        print("[env.py] Created alembic_version table")
    else:
        # Table exists - check and fix column size if needed
        result = connection.execute(text(f"""
            SELECT data_length FROM all_tab_columns 
            WHERE owner = '{schema_upper}' AND table_name = 'ALEMBIC_VERSION' AND column_name = 'VERSION_NUM'
        """))
        current_size = result.scalar()
        if current_size and current_size < 128:
            print(f"[env.py] Fixing alembic_version column size ({current_size} -> 128)...")
            connection.execute(text(f"ALTER TABLE {SCHEMA}.alembic_version MODIFY version_num VARCHAR2(128)"))
            connection.commit()
            print("[env.py] Fixed alembic_version column")
        else:
            print("[env.py] alembic_version table OK")


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""

    connectable = engine_from_config(
        config.get_section(config.config_ini_section),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        # Ensure alembic_version table exists with correct column size
        _ensure_alembic_version_table(connection)
        
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            version_num_length=128,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
