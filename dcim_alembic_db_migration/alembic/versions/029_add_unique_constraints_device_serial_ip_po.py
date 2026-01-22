"""add_unique_constraints_device_serial_ip_po

Revision ID: 029_add_unique_constraints_device_serial_ip_po
Revises: 028_remove_unique_constraints_rack_device_type
Create Date: 2025-12-31 10:33:18.518330

"""
from alembic import op
import sqlalchemy as sa
from oracle_helpers import (
    create_unique_constraint_if_not_exists,
    drop_unique_constraint_if_exists,
)


# revision identifiers, used by Alembic.
revision = '029_add_unique_constraints_device_serial_ip_po'
down_revision = '028_remove_unique_constraints_rack_device_type'
branch_labels = None
depends_on = None

SCHEMA = 'dcim'
TABLE_NAME = 'dcim_device'


def upgrade():
    """Add unique constraints to serial_no, ip, and po_number in dcim_device table."""
    create_unique_constraint_if_not_exists(
        SCHEMA, 
        'uq_dcim_device_serial_no', 
        TABLE_NAME, 
        ['serial_no']
    )
    create_unique_constraint_if_not_exists(
        SCHEMA, 
        'uq_dcim_device_ip', 
        TABLE_NAME, 
        ['ip']
    )
   
    drop_unique_constraint_if_exists('dcim', 'dcim_asset_owner', 'name')
    drop_unique_constraint_if_exists('dcim', 'dcim_device_po_number', 'name')


def downgrade():
    """Remove unique constraints from serial_no, ip, and po_number in dcim_device table."""
    drop_unique_constraint_if_exists(SCHEMA, TABLE_NAME, 'serial_no')
    drop_unique_constraint_if_exists(SCHEMA, TABLE_NAME, 'ip')
    create_unique_constraint_if_not_exists('dcim', 'uq_dcim_asset_owner_name', 'dcim_asset_owner', ['name'])
    create_unique_constraint_if_not_exists('dcim', 'uq_dcim_device_po_number', 'dcim_device', ['po_number'])

