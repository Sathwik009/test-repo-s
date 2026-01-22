"""Complete initial schema with all tables

Revision ID: 001_complete_schema
Revises: 
Create Date: 2025-12-16

This migration creates all DCIM tables including infrastructure, devices, users, and RBAC.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import oracle

# revision identifiers, used by Alembic.
revision: str = '001_complete_schema'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create all DCIM tables."""
    
    # User and Authentication
    op.create_table(
        'dcim_user',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('full_name', sa.String(length=255), nullable=True),
        sa.Column('is_active', sa.Boolean(), server_default=sa.text('1'), nullable=False),
        sa.Column('created_at', oracle.DATE(), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('last_login', oracle.DATE(), nullable=True),
        sa.Column('description', sa.String(length=255), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('name'),
        sa.UniqueConstraint('email'),
        schema='dcim'
    )
    
    op.create_table(
        'dcim_user_token',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('token_key', sa.String(length=255), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('created', oracle.DATE(), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('expires', oracle.DATE(), nullable=True),
        sa.Column('last_used', oracle.DATE(), nullable=True),
        sa.Column('token_type', sa.String(length=10), nullable=True),
        sa.Column('description', sa.String(length=255), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['dcim.dcim_user.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('token_key'),
        schema='dcim'
    )
    op.create_index('ix_dcim_user_token_user_id', 'dcim_user_token', ['user_id'], unique=False, schema='dcim')
    
    # Infrastructure Hierarchy
    op.create_table(
        'dcim_location',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('description', sa.String(length=255), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('name'),
        schema='dcim'
    )
    
    op.create_table(
        'dcim_building',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('status', sa.String(length=255), nullable=False),
        sa.Column('location_id', sa.Integer(), nullable=False),
        sa.Column('description', sa.String(length=255), nullable=True),
        sa.ForeignKeyConstraint(['location_id'], ['dcim.dcim_location.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('name'),
        schema='dcim'
    )
    op.create_index('ix_dcim_dcim_building_location_id', 'dcim_building', ['location_id'], unique=False, schema='dcim')
    
    op.create_table(
        'dcim_wing',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('location_id', sa.Integer(), nullable=False),
        sa.Column('building_id', sa.Integer(), nullable=False),
        sa.Column('description', sa.String(length=255), nullable=True),
        sa.ForeignKeyConstraint(['building_id'], ['dcim.dcim_building.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['location_id'], ['dcim.dcim_location.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        schema='dcim'
    )
    op.create_index('ix_dcim_dcim_wing_building_id', 'dcim_wing', ['building_id'], unique=False, schema='dcim')
    op.create_index('ix_dcim_dcim_wing_location_id', 'dcim_wing', ['location_id'], unique=False, schema='dcim')
    
    op.create_table(
        'dcim_floor',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('location_id', sa.Integer(), nullable=False),
        sa.Column('building_id', sa.Integer(), nullable=False),
        sa.Column('wing_id', sa.Integer(), nullable=False),
        sa.Column('description', sa.String(length=255), nullable=True),
        sa.ForeignKeyConstraint(['building_id'], ['dcim.dcim_building.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['location_id'], ['dcim.dcim_location.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['wing_id'], ['dcim.dcim_wing.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        schema='dcim'
    )
    op.create_index('ix_dcim_dcim_floor_building_id', 'dcim_floor', ['building_id'], unique=False, schema='dcim')
    op.create_index('ix_dcim_dcim_floor_location_id', 'dcim_floor', ['location_id'], unique=False, schema='dcim')
    op.create_index('ix_dcim_dcim_floor_wing_id', 'dcim_floor', ['wing_id'], unique=False, schema='dcim')
    
    op.create_table(
        'dcim_datacenter',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('location_id', sa.Integer(), nullable=False),
        sa.Column('building_id', sa.Integer(), nullable=False),
        sa.Column('wing_id', sa.Integer(), nullable=False),
        sa.Column('floor_id', sa.Integer(), nullable=False),
        sa.Column('description', sa.String(length=255), nullable=True),
        sa.ForeignKeyConstraint(['building_id'], ['dcim.dcim_building.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['floor_id'], ['dcim.dcim_floor.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['location_id'], ['dcim.dcim_location.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['wing_id'], ['dcim.dcim_wing.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        schema='dcim'
    )
    op.create_index('ix_dcim_dcim_datacenter_building_id', 'dcim_datacenter', ['building_id'], unique=False, schema='dcim')
    op.create_index('ix_dcim_dcim_datacenter_floor_id', 'dcim_datacenter', ['floor_id'], unique=False, schema='dcim')
    op.create_index('ix_dcim_dcim_datacenter_location_id', 'dcim_datacenter', ['location_id'], unique=False, schema='dcim')
    op.create_index('ix_dcim_dcim_datacenter_wing_id', 'dcim_datacenter', ['wing_id'], unique=False, schema='dcim')
    
    # Device Catalog
    op.create_table(
        'dcim_make',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('description', sa.String(length=255), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('name'),
        schema='dcim'
    )
    
    op.create_table(
        'dcim_device_type',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('make_id', sa.Integer(), nullable=False),
        sa.Column('description', sa.String(length=255), nullable=True),
        sa.ForeignKeyConstraint(['make_id'], ['dcim.dcim_make.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('name'),
        schema='dcim'
    )
    op.create_index('ix_dcim_dcim_device_type_make_id', 'dcim_device_type', ['make_id'], unique=False, schema='dcim')
    
    op.create_table(
        'dcim_model',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('make_id', sa.Integer(), nullable=False),
        sa.Column('device_type_id', sa.Integer(), nullable=False),
        sa.Column('height', sa.Integer(), nullable=False),
        sa.Column('description', sa.String(length=255), nullable=True),
        sa.Column('front_image', sa.Text(), nullable=True),
        sa.Column('rear_image', sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(['device_type_id'], ['dcim.dcim_device_type.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['make_id'], ['dcim.dcim_make.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('name'),
        schema='dcim'
    )
    op.create_index('ix_dcim_dcim_model_device_type_id', 'dcim_model', ['device_type_id'], unique=False, schema='dcim')
    op.create_index('ix_dcim_dcim_model_make_id', 'dcim_model', ['make_id'], unique=False, schema='dcim')
    
    # Metadata Tables
    op.create_table(
        'dcim_asset_owner',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('location_id', sa.Integer(), nullable=True),
        sa.Column('description', sa.String(length=255), nullable=True),
        sa.ForeignKeyConstraint(['location_id'], ['dcim.dcim_location.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('name'),
        schema='dcim'
    )
    op.create_index('ix_dcim_dcim_asset_owner_location_id', 'dcim_asset_owner', ['location_id'], unique=False, schema='dcim')
    
    op.create_table(
        'dcim_applications_mapped',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('asset_owner_id', sa.Integer(), nullable=True),
        sa.Column('description', sa.String(length=255), nullable=True),
        sa.ForeignKeyConstraint(['asset_owner_id'], ['dcim.dcim_asset_owner.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
        schema='dcim'
    )
    op.create_index('ix_dcim_dcim_applications_mapped_asset_owner_id', 'dcim_applications_mapped', ['asset_owner_id'], unique=False, schema='dcim')
    op.create_index('ix_dcim_dcim_applications_mapped_name', 'dcim_applications_mapped', ['name'], unique=False, schema='dcim')
    
    # Rack Management
    op.create_table(
        'dcim_rack',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('building_id', sa.Integer(), nullable=False),
        sa.Column('location_id', sa.Integer(), nullable=False),
        sa.Column('wing_id', sa.Integer(), nullable=False),
        sa.Column('floor_id', sa.Integer(), nullable=False),
        sa.Column('datacenter_id', sa.Integer(), nullable=False),
        sa.Column('status', sa.String(length=255), nullable=False),
        sa.Column('height', sa.Integer(), nullable=True),
        sa.Column('space_used', sa.Integer(), nullable=False),
        sa.Column('space_available', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('last_updated', sa.DateTime(), nullable=False),
        sa.Column('description', sa.String(length=255), nullable=True),
        sa.ForeignKeyConstraint(['building_id'], ['dcim.dcim_building.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['datacenter_id'], ['dcim.dcim_datacenter.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['floor_id'], ['dcim.dcim_floor.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['location_id'], ['dcim.dcim_location.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['wing_id'], ['dcim.dcim_wing.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('name'),
        schema='dcim'
    )
    op.create_index('ix_dcim_dcim_rack_building_id', 'dcim_rack', ['building_id'], unique=False, schema='dcim')
    op.create_index('ix_dcim_dcim_rack_datacenter_id', 'dcim_rack', ['datacenter_id'], unique=False, schema='dcim')
    op.create_index('ix_dcim_dcim_rack_floor_id', 'dcim_rack', ['floor_id'], unique=False, schema='dcim')
    op.create_index('ix_dcim_dcim_rack_location_id', 'dcim_rack', ['location_id'], unique=False, schema='dcim')
    op.create_index('ix_dcim_dcim_rack_wing_id', 'dcim_rack', ['wing_id'], unique=False, schema='dcim')
    
    # Devices
    op.create_table(
        'dcim_device',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('serial_no', sa.String(length=255), nullable=True),
        sa.Column('position', sa.Integer(), nullable=True),
        sa.Column('face_front', sa.Boolean(), nullable=False),
        sa.Column('face_rear', sa.Boolean(), nullable=False),
        sa.Column('status', sa.String(length=255), nullable=False),
        sa.Column('devicetype_id', sa.Integer(), nullable=True),
        sa.Column('building_id', sa.Integer(), nullable=False),
        sa.Column('location_id', sa.Integer(), nullable=False),
        sa.Column('rack_id', sa.Integer(), nullable=True),
        sa.Column('dc_id', sa.Integer(), nullable=True),
        sa.Column('wings_id', sa.Integer(), nullable=True),
        sa.Column('floor_id', sa.Integer(), nullable=True),
        sa.Column('make_id', sa.Integer(), nullable=True),
        sa.Column('model_id', sa.Integer(), nullable=True),
        sa.Column('ip', sa.String(length=255), nullable=True),
        sa.Column('po_number', sa.String(length=255), nullable=True),
        sa.Column('asset_user', sa.String(length=255), nullable=False),
        sa.Column('applications_mapped_id', sa.Integer(), nullable=True),
        sa.Column('warranty_start_date', sa.Date(), nullable=True),
        sa.Column('warranty_end_date', sa.Date(), nullable=True),
        sa.Column('amc_start_date', sa.Date(), nullable=True),
        sa.Column('amc_end_date', sa.Date(), nullable=True),
        sa.Column('space_required', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('last_updated', sa.DateTime(), nullable=False),
        sa.Column('description', sa.String(length=255), nullable=True),
        sa.ForeignKeyConstraint(['applications_mapped_id'], ['dcim.dcim_applications_mapped.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['building_id'], ['dcim.dcim_building.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['dc_id'], ['dcim.dcim_datacenter.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['devicetype_id'], ['dcim.dcim_device_type.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['floor_id'], ['dcim.dcim_floor.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['location_id'], ['dcim.dcim_location.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['make_id'], ['dcim.dcim_make.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['model_id'], ['dcim.dcim_model.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['rack_id'], ['dcim.dcim_rack.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['wings_id'], ['dcim.dcim_wing.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('name'),
        schema='dcim'
    )
    op.create_index('ix_dcim_dcim_device_applications_mapped_id', 'dcim_device', ['applications_mapped_id'], unique=False, schema='dcim')
    op.create_index('ix_dcim_dcim_device_building_id', 'dcim_device', ['building_id'], unique=False, schema='dcim')
    op.create_index('ix_dcim_dcim_device_dc_id', 'dcim_device', ['dc_id'], unique=False, schema='dcim')
    op.create_index('ix_dcim_dcim_device_floor_id', 'dcim_device', ['floor_id'], unique=False, schema='dcim')
    op.create_index('ix_dcim_dcim_device_location_id', 'dcim_device', ['location_id'], unique=False, schema='dcim')
    op.create_index('ix_dcim_dcim_device_make_id', 'dcim_device', ['make_id'], unique=False, schema='dcim')
    op.create_index('ix_dcim_dcim_device_model_id', 'dcim_device', ['model_id'], unique=False, schema='dcim')
    op.create_index('ix_dcim_dcim_device_rack_id', 'dcim_device', ['rack_id'], unique=False, schema='dcim')
    op.create_index('ix_dcim_dcim_device_serial_no', 'dcim_device', ['serial_no'], unique=False, schema='dcim')
    op.create_index('ix_dcim_dcim_device_wings_id', 'dcim_device', ['wings_id'], unique=False, schema='dcim')
    
    # RBAC Tables
    op.create_table(
        'dcim_rbac_role',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('code', sa.String(length=255), nullable=False),
        sa.Column('is_active', sa.Boolean(), server_default=sa.text('1'), nullable=False),
        sa.Column('description', sa.String(length=255), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('code'),
        schema='dcim'
    )
    op.create_index('ix_dcim_rbac_role_name', 'dcim_rbac_role', ['name'], unique=False, schema='dcim')
    
    op.create_table(
        'dcim_rbac_user_role',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('role_id', sa.Integer(), nullable=False),
        sa.Column('description', sa.String(length=255), nullable=True),
        sa.ForeignKeyConstraint(['role_id'], ['dcim.dcim_rbac_role.id'], ),
        sa.ForeignKeyConstraint(['user_id'], ['dcim.dcim_user.id'], ),
        sa.PrimaryKeyConstraint('id'),
        schema='dcim'
    )
    op.create_index('ix_dcim_rbac_user_role_user_id', 'dcim_rbac_user_role', ['user_id'], unique=False, schema='dcim')
    op.create_index('ix_dcim_rbac_user_role_role_id', 'dcim_rbac_user_role', ['role_id'], unique=False, schema='dcim')
    
    op.create_table(
        'dcim_user_location_access',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('location_id', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['location_id'], ['dcim.dcim_location.id'], ),
        sa.ForeignKeyConstraint(['user_id'], ['dcim.dcim_user.id'], ),
        sa.PrimaryKeyConstraint('id'),
        schema='dcim'
    )
    op.create_index('uq_dcim_user_loc_access_user_location', 'dcim_user_location_access', ['user_id', 'location_id'], unique=True, schema='dcim')
    op.create_index('ix_dcim_user_loc_access_user_id', 'dcim_user_location_access', ['user_id'], unique=False, schema='dcim')
    op.create_index('ix_dcim_user_loc_access_location_id', 'dcim_user_location_access', ['location_id'], unique=False, schema='dcim')
    
    # Menu and Permissions
    op.create_table(
        'dcim_menu',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('header_name', sa.String(length=255), nullable=False),
        sa.Column('icon', sa.String(length=255), nullable=True),
        sa.Column('code', sa.String(length=255), nullable=False),
        sa.Column('sort_order', sa.Integer(), nullable=True),
        sa.Column('is_active', sa.Boolean(), server_default=sa.text('1'), nullable=False),
        sa.Column('description', sa.String(length=255), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('code'),
        schema='dcim'
    )
    op.create_index('ix_dcim_menu_sort_order', 'dcim_menu', ['sort_order'], unique=False, schema='dcim')
    
    op.create_table(
        'dcim_sub_menu',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('menu_id', sa.Integer(), nullable=False),
        sa.Column('display_name', sa.String(length=255), nullable=False),
        sa.Column('page_url', sa.String(length=255), nullable=False),
        sa.Column('icon', sa.String(length=255), nullable=True),
        sa.Column('code', sa.String(length=255), nullable=False),
        sa.Column('sort_order', sa.Integer(), nullable=True),
        sa.Column('is_active', sa.Boolean(), server_default=sa.text('1'), nullable=False),
        sa.Column('description', sa.String(length=255), nullable=True),
        sa.ForeignKeyConstraint(['menu_id'], ['dcim.dcim_menu.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('code'),
        schema='dcim'
    )
    op.create_index('ix_dcim_sub_menu_sort_order', 'dcim_sub_menu', ['sort_order'], unique=False, schema='dcim')
    op.create_index('ix_dcim_sub_menu_menu_id', 'dcim_sub_menu', ['menu_id'], unique=False, schema='dcim')
    
    op.create_table('dcim_audit_log',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('time', sa.DateTime(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=True),
        sa.Column('action', sa.String(length=255), nullable=False),
        sa.Column('type', sa.String(length=255), nullable=False),
        sa.Column('object_id', sa.Integer(), nullable=True),
        sa.Column('message', sa.Text(), nullable=True),
        sa.Column('description', sa.String(length=255), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['dcim.dcim_user.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
        schema='dcim'
    )
    op.create_index('ix_dcim_audit_log_type', 'dcim_audit_log', ['type'], unique=False, schema='dcim')
    op.create_index('ix_dcim_audit_log_user_id', 'dcim_audit_log', ['user_id'], unique=False, schema='dcim')

    op.create_table(
        'dcim_rbac_role_sub_menu_access',
        sa.Column('role_id', sa.Integer(), nullable=False),
        sa.Column('sub_menu_id', sa.Integer(), nullable=False),
        sa.Column('can_view', sa.Integer(), server_default=sa.text('1'), nullable=False),
        sa.Column('description', sa.String(length=255), nullable=True),
        sa.ForeignKeyConstraint(['role_id'], ['dcim.dcim_rbac_role.id'], ),
        sa.ForeignKeyConstraint(['sub_menu_id'], ['dcim.dcim_sub_menu.id'], ),
        sa.PrimaryKeyConstraint('role_id', 'sub_menu_id'),
        schema='dcim'
    )
    
    # Create Oracle sequences and triggers for autoincrement
    # Note: We use raw oracledb connection because SQLAlchemy treats :NEW as a bind parameter
    from sqlalchemy import engine_from_config
    from alembic import context
    
    tables_with_id = [
        'dcim_user', 'dcim_user_token', 'dcim_location', 'dcim_building', 'dcim_wing',
        'dcim_floor', 'dcim_datacenter', 'dcim_make', 'dcim_device_type', 'dcim_model',
        'dcim_asset_owner', 'dcim_applications_mapped', 'dcim_rack',
        'dcim_device', 'dcim_rbac_role', 'dcim_rbac_user_role', 'dcim_user_location_access',
        'dcim_menu', 'dcim_sub_menu', 'dcim_audit_log'
    ]
    
    # Get raw connection from current context
    connection = op.get_bind()
    raw_connection = connection.connection.driver_connection
    cursor = raw_connection.cursor()
    
    for table in tables_with_id:
        seq_name = f'{table}_seq'
        trigger_name = f'{table}_trg'
        
        # Create sequence
        op.execute(sa.text(f'CREATE SEQUENCE dcim.{seq_name} START WITH 100 INCREMENT BY 1'))
        
        # Create trigger using raw cursor to avoid bind parameter issues
        trigger_sql = f"""
CREATE OR REPLACE TRIGGER dcim.{trigger_name}
BEFORE INSERT ON dcim.{table}
FOR EACH ROW
BEGIN
    IF :NEW.id IS NULL THEN
        SELECT dcim.{seq_name}.NEXTVAL INTO :NEW.id FROM DUAL;
    END IF;
END;
"""
        cursor.execute(trigger_sql)
    
    # Commit trigger creations
    raw_connection.commit()





def downgrade() -> None:
    """Drop all DCIM tables."""
    # Drop sequences and triggers first
    tables_with_id = [
        'dcim_user', 'dcim_user_token', 'dcim_location', 'dcim_building', 'dcim_wing',
        'dcim_floor', 'dcim_datacenter', 'dcim_make', 'dcim_device_type', 'dcim_model',
        'dcim_asset_owner', 'dcim_applications_mapped', 'dcim_rack',
        'dcim_device', 'dcim_rbac_role', 'dcim_rbac_user_role', 'dcim_user_location_access',
        'dcim_menu', 'dcim_sub_menu', 'dcim_audit_log'
    ]
    
    for table in tables_with_id:
        seq_name = f'{table}_seq'
        trigger_name = f'{table}_trg'
        # Oracle doesn't support IF EXISTS, so we use BEGIN/EXCEPTION blocks
        op.execute(f'''
            BEGIN
                EXECUTE IMMEDIATE 'DROP TRIGGER dcim.{trigger_name}';
            EXCEPTION
                WHEN OTHERS THEN
                    IF SQLCODE != -4080 THEN
                        RAISE;
                    END IF;
            END;
        ''')
        op.execute(f'''
            BEGIN
                EXECUTE IMMEDIATE 'DROP SEQUENCE dcim.{seq_name}';
            EXCEPTION
                WHEN OTHERS THEN
                    IF SQLCODE != -2289 THEN
                        RAISE;
                    END IF;
            END;
        ''')
    
    # Drop tables
    op.drop_table('dcim_audit_log', schema='dcim')
    op.drop_table('dcim_rbac_role_sub_menu_access', schema='dcim')
    op.drop_table('dcim_sub_menu', schema='dcim')
    op.drop_table('dcim_menu', schema='dcim')
    op.drop_table('dcim_user_location_access', schema='dcim')
    op.drop_table('dcim_rbac_user_role', schema='dcim')
    op.drop_table('dcim_rbac_role', schema='dcim')
    op.drop_table('dcim_device', schema='dcim')
    op.drop_table('dcim_rack', schema='dcim')
    op.drop_table('dcim_applications_mapped', schema='dcim')
    op.drop_table('dcim_asset_owner', schema='dcim')
    op.drop_table('dcim_model', schema='dcim')
    op.drop_table('dcim_device_type', schema='dcim')
    op.drop_table('dcim_make', schema='dcim')
    op.drop_table('dcim_datacenter', schema='dcim')
    op.drop_table('dcim_floor', schema='dcim')
    op.drop_table('dcim_wing', schema='dcim')
    op.drop_table('dcim_building', schema='dcim')
    op.drop_table('dcim_location', schema='dcim')
    op.drop_table('dcim_user_token', schema='dcim')
    op.drop_table('dcim_user', schema='dcim')

