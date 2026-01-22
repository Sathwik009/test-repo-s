"""
Alter schema: remove width from rack, clean up image paths

Revision ID: 023_alter_model_device_rack_schema
Revises: 022_create_dcim_user_location_access
Create Date: 2025-12-11 00:00:00.000000

Changes:
- Remove width column from dcim_rack table
- Clean up any front_image_path and rear_image_path columns from dcim_device (if they exist)
Note: Image fields are handled in migration 025 (front_image/rear_image on model)
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from oracle_helpers import (
    SCHEMA,
    add_column_if_not_exists,
    drop_column_if_exists,
)

revision = "023_alter_model_device_rack_schema"
down_revision = "022_create_dcim_user_location_access"
branch_labels = None
depends_on = None



def upgrade() -> None:
    # Note: front_image_path and rear_image_path are no longer used.
    # Migration 025 will add front_image and rear_image to model instead.
    # This migration only handles removing width from rack and cleaning up any old image_path columns.
    
    # Remove front_image_path and rear_image_path from dcim_device (if exists)
    # These were never supposed to be here, but cleaning up just in case
    drop_column_if_exists(SCHEMA, "dcim_device", "front_image_path")
    drop_column_if_exists(SCHEMA, "dcim_device", "rear_image_path")

    # Remove width from dcim_rack (if exists)
    drop_column_if_exists(SCHEMA, "dcim_rack", "width")


def downgrade() -> None:
    # Re-add width to dcim_rack
    add_column_if_not_exists(
        SCHEMA,
        "dcim_rack",
        sa.Column("width", sa.Integer(), nullable=True),
    )

    # Re-add front_image_path and rear_image_path to dcim_device (for downgrade compatibility)
    add_column_if_not_exists(
        SCHEMA,
        "dcim_device",
        sa.Column("front_image_path", sa.String(512), nullable=True),
    )
    add_column_if_not_exists(
        SCHEMA,
        "dcim_device",
        sa.Column("rear_image_path", sa.String(512), nullable=True),
    )

