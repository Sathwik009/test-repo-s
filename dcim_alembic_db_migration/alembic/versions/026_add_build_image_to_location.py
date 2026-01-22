"""add_build_image_to_location

Revision ID: 026_add_build_image_to_location
Revises: 025_move_device_images_to_model
Create Date: 2024-03-23 10:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from oracle_helpers import (
    add_column_if_not_exists,
    drop_column_if_exists,
)


# revision identifiers, used by Alembic.
revision = '026_add_build_image_to_location'
down_revision = '025_move_device_images_to_model'
branch_labels = None
depends_on = None


def upgrade():
    from oracle_helpers import add_column_if_not_exists
    
    # Add build_image column to dcim_location (stores image path string)
    # Using sa.Text() which maps to CLOB in Oracle
    add_column_if_not_exists(
        'dcim',
        'dcim_location',
        sa.Column('build_image', sa.Text(), nullable=True)
    )


def downgrade():
    from oracle_helpers import drop_column_if_exists
    
    # Remove build_image column from dcim_location
    drop_column_if_exists('dcim', 'dcim_location', 'build_image')

