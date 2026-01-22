"""remove_unique_constraints_rack_device_type

Revision ID: 028_remove_unique_constraints_rack_device_type
Revises: 027_add_address_to_building
Create Date: 2024-03-25 10:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from oracle_helpers import (
    drop_unique_constraint_if_exists,
    create_unique_constraint_if_not_exists,
)


# revision identifiers, used by Alembic.
revision = '028_remove_unique_constraints_rack_device_type'
down_revision = '027_add_address_to_building'
branch_labels = None
depends_on = None


def upgrade():
    """Remove unique constraints from rack.name and device_type.name."""
    drop_unique_constraint_if_exists('dcim', 'dcim_rack', 'name')
    drop_unique_constraint_if_exists('dcim', 'dcim_device_type', 'name')


def downgrade():
    """Restore unique constraints on rack.name and device_type.name."""
    create_unique_constraint_if_not_exists('dcim', 'uq_dcim_rack_name', 'dcim_rack', ['name'])
    create_unique_constraint_if_not_exists('dcim', 'uq_dcim_device_type_name', 'dcim_device_type', ['name'])

