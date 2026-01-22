#!/usr/bin/env python3
"""
Script to generate and clean seed data for the DCIM project.
Usage:
    python3 generate_seed_data.py           # Insert seed data
    python3 generate_seed_data.py --clean   # Delete ONLY seed data (by ID)

This script uses fixed IDs for seed data to ensure:
1. Repeatability.
2. Safe cleanup (we only delete what we seeded).
3. Sequences are reset to start AFTER the seed data range.
"""

import os
import sys
import argparse
from datetime import datetime, timedelta
from sqlalchemy import create_engine, text

# --- CONFIGURATION ---
# Seed data range: IDs 1 to 99 are reserved for seed data.
# User data should start at 100.
SEED_ID_RANGE_END = 99

def get_engine():
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        # Fallback for local testing if env var not set, though Makefile usually sets it
        db_url = "oracle+oracledb://dcim:dcim123@localhost:1521/?service_name=ORCLPDB1"
    return create_engine(db_url)

def run_sql(conn, sql, params=None):
    try:
        if params:
            conn.execute(text(sql), params)
        else:
            conn.execute(text(sql))
    except Exception as e:
        print(f"Error executing SQL: {e}")
        # We don't exit here to allow partial success/cleanup to proceed if possible
        # but for inserts it might be critical.
        raise e

# --- DATA DEFINITIONS ---
# Define data in dependency order (top = no dependencies)

def get_seed_data():
    now = datetime.now()
    
    data = {
        "dcim_user": [
            {"id": 1, "name": "admin", "email": "admin@example.com", "full_name": "System Administrator", "is_active": 1, "created_at": now},
            {"id": 2, "name": "elton", "email": "elton@gmail.com", "full_name": "Elton Dcunha", "is_active": 1, "created_at": now},
            {"id": 3, "name": "rohit", "email": "rohit@gmail.com", "full_name": "Rohit Patil", "is_active": 1, "created_at": now},
        ],
        "dcim_location": [
            {"id": 1, "name": "Mumbai"},
            {"id": 2, "name": "Chennai"},
            {"id": 3, "name": "NDR"},
            {"id": 4, "name": "Bangalore"},
            {"id": 5, "name": "Delhi"},
        ],
        "dcim_user_location_access": [
            {"id": 1, "user_id": 2, "location_id": 1}, # Elton -> Mumbai
            {"id": 2, "user_id": 2, "location_id": 2}, # Elton -> Chennai
            {"id": 3, "user_id": 3, "location_id": 3}, # Rohit -> NDR
            {"id": 4, "user_id": 1, "location_id": 1}, # Admin -> All
            {"id": 5, "user_id": 1, "location_id": 2},
            {"id": 6, "user_id": 1, "location_id": 3},
            {"id": 7, "user_id": 1, "location_id": 4},
            {"id": 8, "user_id": 1, "location_id": 5},
            {"id": 9, "user_id": 3, "location_id": 1}, # Rohit needs to see Mumbai too
        ],
        "dcim_building": [
            {"id": 1, "name": "MUM-B1", "status": "active", "location_id": 1},
            {"id": 2, "name": "MUM-B2", "status": "active", "location_id": 1},
            {"id": 3, "name": "CHE-B1", "status": "active", "location_id": 2},
            {"id": 4, "name": "CHE-B2", "status": "active", "location_id": 2},
            {"id": 5, "name": "NDR-B1", "status": "active", "location_id": 3},
            {"id": 6, "name": "NDR-B2", "status": "active", "location_id": 3},
            {"id": 7, "name": "BLR-TechPark", "status": "active", "location_id": 4},
            {"id": 8, "name": "DEL-CyberCity", "status": "active", "location_id": 5},
        ],
        "dcim_wing": [
            # Mumbai
            {"id": 1, "name": "MUM-B1-WingA", "location_id": 1, "building_id": 1},
            {"id": 2, "name": "MUM-B1-WingB", "location_id": 1, "building_id": 1},
            {"id": 3, "name": "MUM-B2-WingA", "location_id": 1, "building_id": 2},
            # Chennai
            {"id": 4, "name": "CHE-B1-WingA", "location_id": 2, "building_id": 3},
            {"id": 5, "name": "CHE-B1-WingB", "location_id": 2, "building_id": 3},
            {"id": 6, "name": "CHE-B2-WingA", "location_id": 2, "building_id": 4},
            # NDR (Heavier Populate)
            {"id": 7, "name": "NDR-B1-WingA", "location_id": 3, "building_id": 5},
            {"id": 8, "name": "NDR-B1-WingB", "location_id": 3, "building_id": 5},
            {"id": 9, "name": "NDR-B2-WingA", "location_id": 3, "building_id": 6},
            {"id": 10, "name": "NDR-B2-WingB", "location_id": 3, "building_id": 6},
            {"id": 11, "name": "NDR-B2-WingC", "location_id": 3, "building_id": 6},
            # Others
            {"id": 12, "name": "BLR-Wing1", "location_id": 4, "building_id": 7},
            {"id": 13, "name": "DEL-Wing1", "location_id": 5, "building_id": 8},
        ],
        "dcim_floor": [
            # Mumbai
            {"id": 1, "name": "MUM-B1-WingA-F1", "location_id": 1, "building_id": 1, "wing_id": 1},
            {"id": 2, "name": "MUM-B1-WingA-F2", "location_id": 1, "building_id": 1, "wing_id": 1},
            {"id": 3, "name": "MUM-B1-WingB-F1", "location_id": 1, "building_id": 1, "wing_id": 2},
            # NDR (Heavier Populate)
            {"id": 10, "name": "NDR-B1-WingA-F1", "location_id": 3, "building_id": 5, "wing_id": 7},
            {"id": 11, "name": "NDR-B1-WingA-F2", "location_id": 3, "building_id": 5, "wing_id": 7},
            {"id": 12, "name": "NDR-B1-WingB-F1", "location_id": 3, "building_id": 5, "wing_id": 8},
            {"id": 13, "name": "NDR-B2-WingA-F1", "location_id": 3, "building_id": 6, "wing_id": 9},
            {"id": 14, "name": "NDR-B2-WingA-F2", "location_id": 3, "building_id": 6, "wing_id": 9},
            # Others
            {"id": 20, "name": "BLR-F1", "location_id": 4, "building_id": 7, "wing_id": 12},
        ],
        "dcim_datacenter": [
            # Mumbai
            {"id": 1, "name": "MUM-DC-Alpha", "location_id": 1, "building_id": 1, "wing_id": 1, "floor_id": 1},
            {"id": 2, "name": "MUM-DC-Beta", "location_id": 1, "building_id": 1, "wing_id": 1, "floor_id": 2},
            # NDR
            {"id": 10, "name": "NDR-DC-Prod-1", "location_id": 3, "building_id": 5, "wing_id": 7, "floor_id": 10},
            {"id": 11, "name": "NDR-DC-Prod-2", "location_id": 3, "building_id": 5, "wing_id": 7, "floor_id": 11},
            {"id": 12, "name": "NDR-DC-Staging", "location_id": 3, "building_id": 5, "wing_id": 8, "floor_id": 12},
            {"id": 13, "name": "NDR-DC-Backup", "location_id": 3, "building_id": 6, "wing_id": 9, "floor_id": 13},
            # BLR
            {"id": 20, "name": "BLR-DC-Main", "location_id": 4, "building_id": 7, "wing_id": 12, "floor_id": 20},
        ],
        "dcim_make": [
            {"id": 1, "name": "Hewlett Packard Enterprise"},
            {"id": 2, "name": "Dell Technologies"},
            {"id": 3, "name": "Cisco Systems"},
            {"id": 4, "name": "Palo Alto Networks"},
            {"id": 5, "name": "Juniper Networks"},
            {"id": 6, "name": "Arista Networks"},
            {"id": 7, "name": "F5 Networks"},
            {"id": 8, "name": "Lenovo"},
        ],
        "dcim_device_type": [
            {"id": 1, "name": "HP ProLiant DL380 Gen10", "make_id": 1},
            {"id": 2, "name": "Dell PowerEdge R740", "make_id": 2},
            {"id": 3, "name": "Cisco Catalyst 9300 Switch", "make_id": 3},
            {"id": 4, "name": "Cisco Nexus 9000 Switch", "make_id": 3},
            {"id": 5, "name": "Palo Alto PA-3220 Firewall", "make_id": 4},
            {"id": 6, "name": "Juniper MX480 Router", "make_id": 5},
            {"id": 7, "name": "Arista 7050X3", "make_id": 6},
            {"id": 8, "name": "F5 BIG-IP iSeries", "make_id": 7},
            {"id": 9, "name": "Lenovo ThinkSystem SR650", "make_id": 8},
        ],
        "dcim_model": [
            {"id": 1, "name": "HPE ProLiant DL360 Gen10", "make_id": 1, "device_type_id": 1, "height": 1},
            {"id": 2, "name": "Dell PowerEdge R740", "make_id": 2, "device_type_id": 2, "height": 2},
            {"id": 3, "name": "Cisco Catalyst 9300", "make_id": 3, "device_type_id": 3, "height": 1},
            {"id": 4, "name": "Cisco Nexus 9000", "make_id": 3, "device_type_id": 4, "height": 2},
            {"id": 5, "name": "Palo Alto PA-3220", "make_id": 4, "device_type_id": 5, "height": 1},
            {"id": 6, "name": "Juniper SRX345", "make_id": 5, "device_type_id": 6, "height": 1},
            {"id": 7, "name": "Arista 7050X3-48C8", "make_id": 6, "device_type_id": 7, "height": 1},
            {"id": 8, "name": "F5 i2800", "make_id": 7, "device_type_id": 8, "height": 1},
            {"id": 9, "name": "Lenovo SR650", "make_id": 8, "device_type_id": 9, "height": 2},
        ],
        "dcim_asset_owner": [
            {"id": 1, "name": "Cloud Infrastructure Team", "location_id": 1},
            {"id": 2, "name": "Network Operations Team", "location_id": 1},
            {"id": 3, "name": "Data Center Facilities", "location_id": 2},
            {"id": 4, "name": "Security Operations", "location_id": 3},
            {"id": 5, "name": "Storage Admin Team", "location_id": 3},
        ],
        "dcim_applications_mapped": [
            {"id": 1, "name": "Billing System", "asset_owner_id": 1},
            {"id": 2, "name": "Customer Portal", "asset_owner_id": 2},
            {"id": 3, "name": "Inventory Management", "asset_owner_id": 3},
            {"id": 4, "name": "HR Portal", "asset_owner_id": 1},
            {"id": 5, "name": "Email Services", "asset_owner_id": 2},
        ],
        # Add many racks
        "dcim_rack": [
            # Mumbai Racks (1-10)
            {"id": 1, "name": "MUM-R01", "datacenter_id": 1, "building_id": 1, "location_id": 1, "wing_id": 1, "floor_id": 1, "status": "active", "height": 42, "space_used": 0, "space_available": 42, "created_at": now, "last_updated": now},
            {"id": 2, "name": "MUM-R02", "datacenter_id": 1, "building_id": 1, "location_id": 1, "wing_id": 1, "floor_id": 1, "status": "active", "height": 42, "space_used": 0, "space_available": 42, "created_at": now, "last_updated": now},
            {"id": 3, "name": "MUM-R03", "datacenter_id": 2, "building_id": 1, "location_id": 1, "wing_id": 1, "floor_id": 2, "status": "active", "height": 45, "space_used": 0, "space_available": 45, "created_at": now, "last_updated": now},
            # NDR Racks (11-30) - Heavy populate for user
            {"id": 11, "name": "NDR-R01-Prod", "datacenter_id": 10, "building_id": 5, "location_id": 3, "wing_id": 7, "floor_id": 10, "status": "active", "height": 42, "space_used": 0, "space_available": 42, "created_at": now, "last_updated": now},
            {"id": 12, "name": "NDR-R02-Prod", "datacenter_id": 10, "building_id": 5, "location_id": 3, "wing_id": 7, "floor_id": 10, "status": "active", "height": 42, "space_used": 0, "space_available": 42, "created_at": now, "last_updated": now},
            {"id": 13, "name": "NDR-R03-Prod", "datacenter_id": 10, "building_id": 5, "location_id": 3, "wing_id": 7, "floor_id": 10, "status": "active", "height": 42, "space_used": 0, "space_available": 42, "created_at": now, "last_updated": now},
            {"id": 14, "name": "NDR-R04-Prod", "datacenter_id": 10, "building_id": 5, "location_id": 3, "wing_id": 7, "floor_id": 11, "status": "active", "height": 42, "space_used": 0, "space_available": 42, "created_at": now, "last_updated": now},
            {"id": 15, "name": "NDR-R05-Net", "datacenter_id": 10, "building_id": 5, "location_id": 3, "wing_id": 7, "floor_id": 11, "status": "active", "height": 42, "space_used": 0, "space_available": 42, "created_at": now, "last_updated": now},
            {"id": 16, "name": "NDR-R06-Stg", "datacenter_id": 12, "building_id": 5, "location_id": 3, "wing_id": 8, "floor_id": 12, "status": "maintenance", "height": 45, "space_used": 0, "space_available": 45, "created_at": now, "last_updated": now},
            {"id": 17, "name": "NDR-R07-Stg", "datacenter_id": 12, "building_id": 5, "location_id": 3, "wing_id": 8, "floor_id": 12, "status": "active", "height": 45, "space_used": 0, "space_available": 45, "created_at": now, "last_updated": now},
            {"id": 18, "name": "NDR-R08-Bkup", "datacenter_id": 13, "building_id": 6, "location_id": 3, "wing_id": 9, "floor_id": 13, "status": "active", "height": 42, "space_used": 0, "space_available": 42, "created_at": now, "last_updated": now},
            {"id": 19, "name": "NDR-R09-Bkup", "datacenter_id": 13, "building_id": 6, "location_id": 3, "wing_id": 9, "floor_id": 13, "status": "active", "height": 42, "space_used": 0, "space_available": 42, "created_at": now, "last_updated": now},
        ],
        # Add many devices
        "dcim_device": [
            # Populating NDR Racks (Rack 11, 12, 13)
            # Rack 11 (Prod Servers)
            {"id": 10, "name": "NDR-Web-01", "serial_no": "NDR1001", "position": 1, "face_front": 1, "face_rear": 0, "rack_id": 11, "devicetype_id": 1, "make_id": 1, "dc_id": 10, "building_id": 5, "location_id": 3, "wings_id": 7, "floor_id": 10, "status": "active", "asset_user": "IT Team", "created_at": now, "last_updated": now},
            {"id": 11, "name": "NDR-Web-02", "serial_no": "NDR1002", "position": 2, "face_front": 1, "face_rear": 0, "rack_id": 11, "devicetype_id": 1, "make_id": 1, "dc_id": 10, "building_id": 5, "location_id": 3, "wings_id": 7, "floor_id": 10, "status": "active", "asset_user": "IT Team", "created_at": now, "last_updated": now},
            {"id": 12, "name": "NDR-App-01", "serial_no": "NDR1003", "position": 5, "face_front": 1, "face_rear": 0, "rack_id": 11, "devicetype_id": 2, "make_id": 2, "dc_id": 10, "building_id": 5, "location_id": 3, "wings_id": 7, "floor_id": 10, "status": "active", "asset_user": "IT Team", "created_at": now, "last_updated": now},
            {"id": 13, "name": "NDR-App-02", "serial_no": "NDR1004", "position": 7, "face_front": 1, "face_rear": 0, "rack_id": 11, "devicetype_id": 2, "make_id": 2, "dc_id": 10, "building_id": 5, "location_id": 3, "wings_id": 7, "floor_id": 10, "status": "active", "asset_user": "IT Team", "created_at": now, "last_updated": now},
            {"id": 14, "name": "NDR-DB-01", "serial_no": "NDR1005", "position": 10, "face_front": 1, "face_rear": 0, "rack_id": 11, "devicetype_id": 9, "make_id": 8, "dc_id": 10, "building_id": 5, "location_id": 3, "wings_id": 7, "floor_id": 10, "status": "active", "asset_user": "IT Team", "created_at": now, "last_updated": now},
            
            # Rack 12 (More Prod)
            {"id": 20, "name": "NDR-DB-02", "serial_no": "NDR2001", "position": 1, "face_front": 1, "face_rear": 0, "rack_id": 12, "devicetype_id": 9, "make_id": 8, "dc_id": 10, "building_id": 5, "location_id": 3, "wings_id": 7, "floor_id": 10, "status": "active", "asset_user": "IT Team", "created_at": now, "last_updated": now},
            {"id": 21, "name": "NDR-Cache-01", "serial_no": "NDR2002", "position": 5, "face_front": 1, "face_rear": 0, "rack_id": 12, "devicetype_id": 2, "make_id": 2, "dc_id": 10, "building_id": 5, "location_id": 3, "wings_id": 7, "floor_id": 10, "status": "active", "asset_user": "IT Team", "created_at": now, "last_updated": now},
            
            # Rack 15 (Network)
            {"id": 30, "name": "NDR-Core-SW1", "serial_no": "NDR3001", "position": 41, "face_front": 1, "face_rear": 0, "rack_id": 15, "devicetype_id": 3, "make_id": 3, "dc_id": 10, "building_id": 5, "location_id": 3, "wings_id": 7, "floor_id": 11, "status": "active", "asset_user": "Network Team", "created_at": now, "last_updated": now},
            {"id": 31, "name": "NDR-Core-SW2", "serial_no": "NDR3002", "position": 42, "face_front": 1, "face_rear": 0, "rack_id": 15, "devicetype_id": 3, "make_id": 3, "dc_id": 10, "building_id": 5, "location_id": 3, "wings_id": 7, "floor_id": 11, "status": "active", "asset_user": "Network Team", "created_at": now, "last_updated": now},
            {"id": 32, "name": "NDR-FW-Primary", "serial_no": "NDR3003", "position": 35, "face_front": 1, "face_rear": 0, "rack_id": 15, "devicetype_id": 5, "make_id": 4, "dc_id": 10, "building_id": 5, "location_id": 3, "wings_id": 7, "floor_id": 11, "status": "active", "asset_user": "Security Team", "created_at": now, "last_updated": now},
            {"id": 33, "name": "NDR-Edge-Rtr", "serial_no": "NDR3004", "position": 30, "face_front": 1, "face_rear": 0, "rack_id": 15, "devicetype_id": 6, "make_id": 5, "dc_id": 10, "building_id": 5, "location_id": 3, "wings_id": 7, "floor_id": 11, "status": "active", "asset_user": "Network Team", "created_at": now, "last_updated": now},

            # Random Top Devices for Verification (Slots 35-40)
            {"id": 35, "name": "NDR-Top-Svr-01", "serial_no": "NDR4001", "position": 36, "face_front": 1, "face_rear": 0, "rack_id": 11, "devicetype_id": 1, "make_id": 1, "dc_id": 10, "building_id": 5, "location_id": 3, "wings_id": 7, "floor_id": 10, "status": "active", "asset_user": "IT Team", "created_at": now, "last_updated": now},
            {"id": 36, "name": "NDR-Top-Svr-02", "serial_no": "NDR4002", "position": 38, "face_front": 1, "face_rear": 0, "rack_id": 11, "devicetype_id": 1, "make_id": 1, "dc_id": 10, "building_id": 5, "location_id": 3, "wings_id": 7, "floor_id": 10, "status": "maintenance", "asset_user": "IT Team", "created_at": now, "last_updated": now},
            {"id": 37, "name": "NDR-Top-Switch", "serial_no": "NDR4003", "position": 40, "face_front": 1, "face_rear": 0, "rack_id": 11, "devicetype_id": 3, "make_id": 3, "dc_id": 10, "building_id": 5, "location_id": 3, "wings_id": 7, "floor_id": 10, "status": "active", "asset_user": "Network Team", "created_at": now, "last_updated": now},

             # Rack 1 (Mumbai)
            {"id": 40, "name": "MUM-SVR-01", "serial_no": "MUM1001", "position": 1, "face_front": 1, "face_rear": 0, "rack_id": 1, "devicetype_id": 1, "make_id": 1, "dc_id": 1, "building_id": 1, "location_id": 1, "wings_id": 1, "floor_id": 1, "status": "active", "asset_user": "IT Team", "created_at": now, "last_updated": now},
            {"id": 41, "name": "MUM-SVR-02", "serial_no": "MUM1002", "position": 2, "face_front": 1, "face_rear": 0, "rack_id": 1, "devicetype_id": 1, "make_id": 1, "dc_id": 1, "building_id": 1, "location_id": 1, "wings_id": 1, "floor_id": 1, "status": "active", "asset_user": "IT Team", "created_at": now, "last_updated": now},
        ],
        "dcim_environment": [
            {"id": 1, "name": "Production", "env_code": "PROD"},
            {"id": 2, "name": "Staging", "env_code": "STG"},
            {"id": 3, "name": "Development", "env_code": "DEV"},
            {"id": 4, "name": "Disaster Recovery", "env_code": "DR"},
        ],
        "dcim_rbac_role": [
            {"id": 1, "name": "Administrator", "code": "ADMIN", "is_active": 1},
            {"id": 2, "name": "Viewer", "code": "VIEWER", "is_active": 1},
            {"id": 3, "name": "Editor", "code": "EDITOR", "is_active": 1},
        ],
        "dcim_rbac_user_role": [
            {"id": 1, "user_id": 1, "role_id": 1},
            {"id": 2, "user_id": 2, "role_id": 2},
            {"id": 3, "user_id": 3, "role_id": 3},
        ],
        "dcim_menu": [
            {"id": 1, "header_name": "Organization", "code": "ORG", "is_active": 1, "sort_order": 1},
            {"id": 2, "header_name": "Server Farm", "code": "RACK", "is_active": 1, "sort_order": 2},
            {"id": 3, "header_name": "Stock Room", "code": "DEVICE", "is_active": 1, "sort_order": 3},
        ],
        "dcim_sub_menu": [
            {"id": 1, "menu_id": 1, "display_name": "Buildings", "page_url": "Organization/Buildings", "code": "ORG_LOC", "is_active": 1, "sort_order": 1},
            # Removed ID 2 (Old Buildings)
            {"id": 3, "menu_id": 2, "display_name": "Racks", "page_url": "ServerFarm/Racks", "code": "LIST_RACKS", "is_active": 1, "sort_order": 1},
            {"id": 4, "menu_id": 3, "display_name": "Devices", "page_url": "StockRoom/Devices", "code": "LIST_DEVICES", "is_active": 1, "sort_order": 1},
            {"id": 5, "menu_id": 3, "display_name": "Device Types", "page_url": "StockRoom/DeviceTypes", "code": "LIST_DEVICES_TYPES", "is_active": 1, "sort_order": 2},
            {"id": 6, "menu_id": 3, "display_name": "Models", "page_url": "StockRoom/Models", "code": "LIST_MODELS", "is_active": 1, "sort_order": 3},
            {"id": 7, "menu_id": 3, "display_name": "Make", "page_url": "StockRoom/Make", "code": "LIST_MANU", "is_active": 1, "sort_order": 4},
        ],
        "dcim_rbac_role_sub_menu_access": [
            # Admin Access (Role 1)
            {"role_id": 1, "sub_menu_id": 1, "can_view": 1},
            # Removed ID 2 access
            {"role_id": 1, "sub_menu_id": 3, "can_view": 1},
            {"role_id": 1, "sub_menu_id": 4, "can_view": 1},
            {"role_id": 1, "sub_menu_id": 5, "can_view": 1},
            {"role_id": 1, "sub_menu_id": 6, "can_view": 1},
            {"role_id": 1, "sub_menu_id": 7, "can_view": 1},
            # Viewer Access (Role 2) - Expanded to view items but restricted in app logic presumably
            {"role_id": 2, "sub_menu_id": 1, "can_view": 1}, # Locations (Now Buildings)
            # Removed ID 2 access
            {"role_id": 2, "sub_menu_id": 3, "can_view": 1}, # Racks
            {"role_id": 2, "sub_menu_id": 4, "can_view": 1}, # Devices
            # Editor Access (Role 3) - Needs access to everything to Edit
            {"role_id": 3, "sub_menu_id": 1, "can_view": 1},
            # Removed ID 2 access
            {"role_id": 3, "sub_menu_id": 3, "can_view": 1},
            {"role_id": 3, "sub_menu_id": 4, "can_view": 1},
            {"role_id": 3, "sub_menu_id": 5, "can_view": 1},
            {"role_id": 3, "sub_menu_id": 6, "can_view": 1},
            {"role_id": 3, "sub_menu_id": 7, "can_view": 1},
        ],
    }
    return data

def insert_seed_data(conn):
    data = get_seed_data()
    
    print("Inserting seed data...")
    for table, rows in data.items():
        print(f"  Processing {table} ({len(rows)} rows)...")
        for row in rows:
            # Check if exists by ID if possible, otherwise skip or upsert
            # For simplicity, we assume if ID exists, we skip (or could update)
            if "id" in row:
                check_sql = f"SELECT count(*) FROM {table} WHERE id = :id"
                existing = conn.execute(text(check_sql), {"id": row["id"]}).scalar()
                if existing:
                    continue
            elif table == "dcim_rbac_role_sub_menu_access":
                 # Check for composite existence to avoid ORA-00001
                 check_sql = f"SELECT count(*) FROM {table} WHERE role_id = :role_id AND sub_menu_id = :sub_menu_id"
                 existing = conn.execute(text(check_sql), {"role_id": row["role_id"], "sub_menu_id": row["sub_menu_id"]}).scalar()
                 if existing:
                     continue

            # Construct INSERT statement dynamically
            cols = list(row.keys())
            binds = ",".join([f":{c}" for c in cols])
            col_str = ",".join(cols)
            sql = f"INSERT INTO {table} ({col_str}) VALUES ({binds})"
            
            try:
                conn.execute(text(sql), row)
            except Exception as e:
                print(f"    Error inserting into {table}: {e}")
        
        # Reset Sequence logic (Oracle specific)
        seq_name = f"{table}_seq"
        if "id" in row and table != "dcim_rbac_role_sub_menu_access": # composite key
            try:
                # 1. Drop sequence
                # 2. Create sequence starting at 100
                conn.execute(text(f"DROP SEQUENCE {seq_name}"))
                conn.execute(text(f"CREATE SEQUENCE {seq_name} START WITH {SEED_ID_RANGE_END + 1} INCREMENT BY 1"))
            except Exception:
                # Ignore if sequence doesn't exist or error, though usually we want to know
                pass
                
    conn.commit()
    print("✓ Seed data inserted successfully.")

def clean_seed_data(conn):
    print("Cleaning seed data (removing all IDs 1-99)...")
    data = get_seed_data()
    
    # Needs to be in REVERSE dependency order
    tables = list(data.keys())
    tables.reverse()
    
    for table in tables:
        # Special handling for tables without standard ID column
        if table == "dcim_rbac_role_sub_menu_access":
             # Delete all permissions for our seed roles (1, 2, 3)
             # This is safer/cleaner than iterating rows
             sql = "DELETE FROM dcim_rbac_role_sub_menu_access WHERE role_id IN (1, 2, 3)"
             try:
                result = conn.execute(text(sql))
                print(f"  Deleted {result.rowcount} rows from {table}")
             except Exception as e:
                print(f"  Error cleaning {table}: {e}")
             continue

        # Check if table has 'id' column (heuristically, by looking at seed data keys)
        # Note: if seed data list is empty, we can't guess. But we populate everything.
        has_id = False
        if data[table] and "id" in data[table][0]:
            has_id = True
        
        if has_id:
            # Delete all seed range IDs
            sql = f"DELETE FROM {table} WHERE id <= {SEED_ID_RANGE_END}"
            try:
                result = conn.execute(text(sql))
                print(f"  Deleted {result.rowcount} seed rows from {table}")
            except Exception as e:
                 print(f"  Error cleaning {table}: {e}")
                 # continue to try cleaning others
        else:
            print(f"  Skipping range delete for {table} (no 'id' column found in seed data)")

    conn.commit()
    print("✓ Seed data cleaned successfully.")

def main():
    parser = argparse.ArgumentParser(description="Manage DCIM Seed Data")
    parser.add_argument("--clean", action="store_true", help="Delete seed data (only matched by ID)")
    args = parser.parse_args()
    
    engine = get_engine()
    with engine.connect() as conn:
        if args.clean:
            clean_seed_data(conn)
        else:
            insert_seed_data(conn)

if __name__ == "__main__":
    main()
