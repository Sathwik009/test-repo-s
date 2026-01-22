"""
create dcim_datacenter table

Revision ID: 007_create_dcim_datacenter
Revises: 006_create_dcim_floor
Create Date: 2025-11-20 00:00:07.000000
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from oracle_helpers import (
    SCHEMA,
    table_exists,
    index_exists,
    create_sequence_if_not_exists,
    create_trigger_for_autoincrement,
    drop_trigger_if_exists,
    drop_sequence_if_exists,
)

revision = "007_create_dcim_datacenter"
down_revision = "006_create_dcim_floor"
branch_labels = None
depends_on = None

TABLE_NAME = "dcim_datacenter"
SEQ_NAME = f"{TABLE_NAME}_seq"
TRG_NAME = f"{TABLE_NAME}_trg"


def _create_table() -> None:
    if not table_exists(SCHEMA, TABLE_NAME):
        op.create_table(
            TABLE_NAME,
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("name", sa.String(255), nullable=False),
            sa.Column("location_id", sa.Integer(), sa.ForeignKey("dcim.dcim_location.id"), nullable=False),
            sa.Column("building_id", sa.Integer(), sa.ForeignKey("dcim.dcim_building.id"), nullable=False),
            sa.Column("wing_id", sa.Integer(), sa.ForeignKey("dcim.dcim_wing.id"), nullable=False),
            sa.Column("floor_id", sa.Integer(), sa.ForeignKey("dcim.dcim_floor.id"), nullable=False),
            sa.Column("description", sa.String(255), nullable=True),
            schema=SCHEMA,
        )

    if not index_exists(SCHEMA, "ix_dcim_datacenter_location_id"):
        op.create_index("ix_dcim_datacenter_location_id", TABLE_NAME, ["location_id"], schema=SCHEMA)
    if not index_exists(SCHEMA, "ix_dcim_datacenter_building_id"):
        op.create_index("ix_dcim_datacenter_building_id", TABLE_NAME, ["building_id"], schema=SCHEMA)
    if not index_exists(SCHEMA, "ix_dcim_datacenter_wing_id"):
        op.create_index("ix_dcim_datacenter_wing_id", TABLE_NAME, ["wing_id"], schema=SCHEMA)
    if not index_exists(SCHEMA, "ix_dcim_datacenter_floor_id"):
        op.create_index("ix_dcim_datacenter_floor_id", TABLE_NAME, ["floor_id"], schema=SCHEMA)


def _create_sequence_and_trigger() -> None:
    create_sequence_if_not_exists(SCHEMA, SEQ_NAME)
    create_trigger_for_autoincrement(SCHEMA, TABLE_NAME, TRG_NAME, SEQ_NAME)


def _update_table() -> None:
    pass


def upgrade() -> None:
    _create_table()
    _create_sequence_and_trigger()
    _update_table()


def downgrade() -> None:
    drop_trigger_if_exists(SCHEMA, TRG_NAME)
    drop_sequence_if_exists(SCHEMA, SEQ_NAME)
    op.drop_index("ix_dcim_datacenter_floor_id", table_name=TABLE_NAME, schema=SCHEMA)
    op.drop_index("ix_dcim_datacenter_wing_id", table_name=TABLE_NAME, schema=SCHEMA)
    op.drop_index("ix_dcim_datacenter_building_id", table_name=TABLE_NAME, schema=SCHEMA)
    op.drop_index("ix_dcim_datacenter_location_id", table_name=TABLE_NAME, schema=SCHEMA)
    op.drop_table(TABLE_NAME, schema=SCHEMA)
