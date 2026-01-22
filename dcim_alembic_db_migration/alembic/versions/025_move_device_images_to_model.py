"""move_device_images_to_model

Revision ID: 025_move_device_images_to_model
Revises: 023_alter_model_device_rack_schema
Create Date: 2024-03-22 10:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from oracle_helpers import (
    add_column_if_not_exists,
    drop_column_if_exists,
    column_exists,
    index_exists,
)


# revision identifiers, used by Alembic.
revision = '025_move_device_images_to_model'
down_revision = '023_alter_model_device_rack_schema'
branch_labels = None
depends_on = None


def upgrade():
    from oracle_helpers import (
        add_column_if_not_exists,
        drop_column_if_exists,
        column_exists,
        index_exists,
    )
    
    # 1. Add front_image and rear_image to dcim_model (String type to match model definition)
    # We use String to support Base64 strings, matching the model definition
    add_column_if_not_exists(
        'dcim',
        'dcim_model',
        sa.Column('front_image', sa.String(), nullable=True)
    )
    add_column_if_not_exists(
        'dcim',
        'dcim_model',
        sa.Column('rear_image', sa.String(), nullable=True)
    )

    # 2. Add model_id to dcim_device if it doesn't exist
    if not column_exists('dcim', 'dcim_device', 'model_id'):
        op.add_column('dcim_device', sa.Column('model_id', sa.Integer(), nullable=True), schema='dcim')
        
        # Create foreign key constraint
        op.create_foreign_key(
            'fk_dcim_device_model_id',
            'dcim_device', 'dcim_model',
            ['model_id'], ['id'],
            source_schema='dcim', referent_schema='dcim',
            ondelete='SET NULL'
        )
        
        # Create index for model_id
        if not index_exists('dcim', 'ix_dcim_device_model_id'):
            op.create_index('ix_dcim_device_model_id', 'dcim_device', ['model_id'], schema='dcim')

    # 3. Drop front_image and rear_image from dcim_device if they exist
    # Note: This effectively deletes existing image data on devices, as per plan.
    drop_column_if_exists('dcim', 'dcim_device', 'front_image')
    drop_column_if_exists('dcim', 'dcim_device', 'rear_image')


def downgrade():
    from oracle_helpers import (
        add_column_if_not_exists,
        drop_column_if_exists,
        index_exists,
    )
    
    # 1. Add back columns to dcim_device
    add_column_if_not_exists(
        'dcim',
        'dcim_device',
        sa.Column('front_image', sa.String(), nullable=True)
    )
    add_column_if_not_exists(
        'dcim',
        'dcim_device',
        sa.Column('rear_image', sa.String(), nullable=True)
    )

    # 2. Drop model_id from dcim_device
    try:
        op.drop_constraint('fk_dcim_device_model_id', 'dcim_device', schema='dcim', type_='foreignkey')
    except Exception:
        pass  # Constraint might not exist
    
    if index_exists('dcim', 'ix_dcim_device_model_id'):
        op.drop_index('ix_dcim_device_model_id', table_name='dcim_device', schema='dcim')
    
    drop_column_if_exists('dcim', 'dcim_device', 'model_id')

    # 3. Drop columns from dcim_model
    drop_column_if_exists('dcim', 'dcim_model', 'front_image')
    drop_column_if_exists('dcim', 'dcim_model', 'rear_image')
