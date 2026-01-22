"""add_power_details_to_rack

Revision ID: 030_add_power_details_to_rack
Revises: 029_add_unique_constraints_device_serial_ip_po
Create Date: 2026-01-07 11:45:00.000000

"""
from alembic import op
import sqlalchemy as sa
from oracle_helpers import (
    add_column_if_not_exists,
    drop_column_if_exists,
)


# revision identifiers, used by Alembic.
revision = '030_add_power_details_to_rack'
down_revision = '029_add_unique_constraints_device_serial_ip_po'
branch_labels = None
depends_on = None


def upgrade():
    # Add power related columns to dcim_rack
    add_column_if_not_exists(
        'dcim',
        'dcim_rack',
        sa.Column('power_kw_source_a', sa.String(255), nullable=True)
    )
    add_column_if_not_exists(
        'dcim',
        'dcim_rack',
        sa.Column('power_kw_source_b', sa.String(255), nullable=True)
    )
    add_column_if_not_exists(
        'dcim',
        'dcim_rack',
        sa.Column('total_utilisation', sa.String(255), nullable=True)
    )


def downgrade():
    # Remove power related columns from dcim_rack
    drop_column_if_exists('dcim', 'dcim_rack', 'power_kw_source_a')
    drop_column_if_exists('dcim', 'dcim_rack', 'power_kw_source_b')
    drop_column_if_exists('dcim', 'dcim_rack', 'total_utilisation')
