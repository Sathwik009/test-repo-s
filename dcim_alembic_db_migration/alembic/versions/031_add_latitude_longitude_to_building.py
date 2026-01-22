"""add_latitude_longitude_to_building

Revision ID: 031_add_latitude_longitude_to_building
Revises: 030_add_power_details_to_rack
Create Date: 2026-01-15 10:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from oracle_helpers import (
    add_column_if_not_exists,
    drop_column_if_exists,
)


# revision identifiers, used by Alembic.
revision = '031_add_latitude_longitude_to_building'
down_revision = '030_add_power_details_to_rack'
branch_labels = None
depends_on = None


def upgrade():
    # Add latitude column to dcim_building
    add_column_if_not_exists(
        'dcim',
        'dcim_building',
        sa.Column('latitude', sa.Numeric(precision=10, scale=8), nullable=True)
    )
    
    # Add longitude column to dcim_building
    add_column_if_not_exists(
        'dcim',
        'dcim_building',
        sa.Column('longitude', sa.Numeric(precision=11, scale=8), nullable=True)
    )


def downgrade():
    # Remove latitude and longitude columns from dcim_building
    drop_column_if_exists('dcim', 'dcim_building', 'latitude')
    drop_column_if_exists('dcim', 'dcim_building', 'longitude')

