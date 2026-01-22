"""add_address_to_building

Revision ID: 027_add_address_to_building
Revises: 026_add_build_image_to_location
Create Date: 2024-03-24 10:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from oracle_helpers import (
    add_column_if_not_exists,
    drop_column_if_exists,
)


# revision identifiers, used by Alembic.
revision = '027_add_address_to_building'
down_revision = '026_add_build_image_to_location'
branch_labels = None
depends_on = None


def upgrade():
    from oracle_helpers import add_column_if_not_exists
    
    # Add address column to dcim_building
    # Using sa.String(500) for building address
    add_column_if_not_exists(
        'dcim',
        'dcim_building',
        sa.Column('address', sa.String(500), nullable=True)
    )


def downgrade():
    from oracle_helpers import drop_column_if_exists
    
    # Remove address column from dcim_building
    drop_column_if_exists('dcim', 'dcim_building', 'address')

