#!/usr/bin/env python3
"""
Simplified seed script for current schema (without user/RBAC tables)
"""
import os
from datetime import datetime
from sqlalchemy import create_engine, text

def get_engine():
    db_url = os.getenv("DATABASE_URL", "oracle+oracledb://dcim:dcim123@localhost:1521/?service_name=ORCLPDB1")
    return create_engine(db_url)

def seed_data():
    engine = get_engine()
    now = datetime.now()
    
    with engine.connect() as conn:
        print("Seeding database with sample data...")
        
        # Locations
        print("  Inserting locations...")
        locations = [
            (1, "Mumbai", "Mumbai Data Center"),
            (2, "Chennai", "Chennai Data Center"),
            (3, "NDR", "NDR Data Center"),
            (4, "Bangalore", "Bangalore Data Center"),
            (5, "Delhi", "Delhi Data Center"),
        ]
        for loc_id, name, desc in locations:
            conn.execute(text("""
                INSERT INTO dcim.dcim_location (id, name, description)
                VALUES (:id, :name, :description)
            """), {"id": loc_id, "name": name, "description": desc})
        
        # Buildings
        print("  Inserting buildings...")
        buildings = [
            (1, "MUM-B1", "active", 1),
            (2, "MUM-B2", "active", 1),
            (3, "CHE-B1", "active", 2),
            (4, "CHE-B2", "active", 2),
            (5, "NDR-B1", "active", 3),
            (6, "NDR-B2", "active", 3),
            (7, "BLR-TechPark", "active", 4),
            (8, "DEL-CyberCity", "active", 5),
        ]
        for bld_id, name, status, loc_id in buildings:
            conn.execute(text("""
                INSERT INTO dcim.dcim_building (id, name, status, location_id)
                VALUES (:id, :name, :status, :location_id)
            """), {"id": bld_id, "name": name, "status": status, "location_id": loc_id})
        
        # Wings
        print("  Inserting wings...")
        wings = [
            (1, "MUM-B1-WingA", 1, 1),
            (2, "MUM-B1-WingB", 1, 1),
            (3, "MUM-B2-WingA", 1, 2),
            (4, "CHE-B1-WingA", 2, 3),
            (5, "CHE-B1-WingB", 2, 3),
            (6, "CHE-B2-WingA", 2, 4),
            (7, "NDR-B1-WingA", 3, 5),
            (8, "NDR-B1-WingB", 3, 5),
            (9, "NDR-B2-WingA", 3, 6),
            (10, "NDR-B2-WingB", 3, 6),
            (11, "NDR-B2-WingC", 3, 6),
            (12, "BLR-Wing1", 4, 7),
            (13, "DEL-Wing1", 5, 8),
        ]
        for wing_id, name, loc_id, bld_id in wings:
            conn.execute(text("""
                INSERT INTO dcim.dcim_wing (id, name, location_id, building_id)
                VALUES (:id, :name, :location_id, :building_id)
            """), {"id": wing_id, "name": name, "location_id": loc_id, "building_id": bld_id})
        
        # Floors
        print("  Inserting floors...")
        floors = [
            (1, "MUM-B1-WingA-F1", 1, 1, 1),
            (2, "MUM-B1-WingA-F2", 1, 1, 1),
            (3, "MUM-B1-WingB-F1", 1, 1, 2),
            (10, "NDR-B1-WingA-F1", 3, 5, 7),
            (11, "NDR-B1-WingA-F2", 3, 5, 7),
            (12, "NDR-B1-WingB-F1", 3, 5, 8),
            (13, "NDR-B2-WingA-F1", 3, 6, 9),
            (14, "NDR-B2-WingA-F2", 3, 6, 9),
            (20, "BLR-F1", 4, 7, 12),
        ]
        for floor_id, name, loc_id, bld_id, wing_id in floors:
            conn.execute(text("""
                INSERT INTO dcim.dcim_floor (id, name, location_id, building_id, wing_id)
                VALUES (:id, :name, :location_id, :building_id, :wing_id)
            """), {"id": floor_id, "name": name, "location_id": loc_id, "building_id": bld_id, "wing_id": wing_id})
        
        # Datacenters
        print("  Inserting datacenters...")
        datacenters = [
            (1, "MUM-DC-Alpha", 1, 1, 1, 1),
            (2, "MUM-DC-Beta", 1, 1, 1, 2),
            (10, "NDR-DC-Prod-1", 3, 5, 7, 10),
            (11, "NDR-DC-Prod-2", 3, 5, 7, 11),
            (12, "NDR-DC-Staging", 3, 5, 8, 12),
            (13, "NDR-DC-Backup", 3, 6, 9, 13),
            (20, "BLR-DC-Main", 4, 7, 12, 20),
        ]
        for dc_id, name, loc_id, bld_id, wing_id, floor_id in datacenters:
            conn.execute(text("""
                INSERT INTO dcim.dcim_datacenter (id, name, location_id, building_id, wing_id, floor_id)
                VALUES (:id, :name, :location_id, :building_id, :wing_id, :floor_id)
            """), {"id": dc_id, "name": name, "location_id": loc_id, "building_id": bld_id, "wing_id": wing_id, "floor_id": floor_id})
        
        # Makes
        print("  Inserting makes...")
        makes = [
            (1, "Hewlett Packard Enterprise"),
            (2, "Dell Technologies"),
            (3, "Cisco Systems"),
            (4, "Palo Alto Networks"),
            (5, "Juniper Networks"),
            (6, "Arista Networks"),
            (7, "F5 Networks"),
            (8, "Lenovo"),
        ]
        for make_id, name in makes:
            conn.execute(text("""
                INSERT INTO dcim.dcim_make (id, name)
                VALUES (:id, :name)
            """), {"id": make_id, "name": name})
        
        # Device Types
        print("  Inserting device types...")
        device_types = [
            (1, "HP ProLiant DL380 Gen10", 1),
            (2, "Dell PowerEdge R740", 2),
            (3, "Cisco Catalyst 9300 Switch", 3),
            (4, "Cisco Nexus 9000 Switch", 3),
            (5, "Palo Alto PA-3220 Firewall", 4),
            (6, "Juniper MX480 Router", 5),
            (7, "Arista 7050X3", 6),
            (8, "F5 BIG-IP iSeries", 7),
            (9, "Lenovo ThinkSystem SR650", 8),
        ]
        for dt_id, name, make_id in device_types:
            conn.execute(text("""
                INSERT INTO dcim.dcim_device_type (id, name, make_id)
                VALUES (:id, :name, :make_id)
            """), {"id": dt_id, "name": name, "make_id": make_id})
        
        # Models
        print("  Inserting models...")
        models = [
            (1, "HPE ProLiant DL360 Gen10", 1, 1, 1),
            (2, "Dell PowerEdge R740", 2, 2, 2),
            (3, "Cisco Catalyst 9300", 3, 3, 1),
            (4, "Cisco Nexus 9000", 3, 4, 2),
            (5, "Palo Alto PA-3220", 4, 5, 1),
            (6, "Juniper SRX345", 5, 6, 1),
            (7, "Arista 7050X3-48C8", 6, 7, 1),
            (8, "F5 i2800", 7, 8, 1),
            (9, "Lenovo SR650", 8, 9, 2),
        ]
        for model_id, name, make_id, dt_id, height in models:
            conn.execute(text("""
                INSERT INTO dcim.dcim_model (id, name, make_id, device_type_id, height)
                VALUES (:id, :name, :make_id, :device_type_id, :height)
            """), {"id": model_id, "name": name, "make_id": make_id, "device_type_id": dt_id, "height": height})
        
        # Asset Owners
        print("  Inserting asset owners...")
        asset_owners = [
            (1, "Cloud Infrastructure Team", 1),
            (2, "Network Operations Team", 1),
            (3, "Data Center Facilities", 2),
            (4, "Security Operations", 3),
            (5, "Storage Admin Team", 3),
        ]
        for ao_id, name, loc_id in asset_owners:
            conn.execute(text("""
                INSERT INTO dcim.dcim_asset_owner (id, name, location_id)
                VALUES (:id, :name, :location_id)
            """), {"id": ao_id, "name": name, "location_id": loc_id})
        
        # Applications Mapped
        print("  Inserting applications...")
        applications = [
            (1, "Billing System", 1),
            (2, "Customer Portal", 2),
            (3, "Inventory Management", 3),
            (4, "HR Portal", 1),
            (5, "Email Services", 2),
        ]
        for app_id, name, ao_id in applications:
            conn.execute(text("""
                INSERT INTO dcim.dcim_applications_mapped (id, name, asset_owner_id)
                VALUES (:id, :name, :asset_owner_id)
            """), {"id": app_id, "name": name, "asset_owner_id": ao_id})
        
        # Racks
        print("  Inserting racks...")
        racks = [
            (1, "MUM-R01", 1, 1, 1, 1, 1, "active", 42, 0, 42, now, now),
            (2, "MUM-R02", 1, 1, 1, 1, 1, "active", 42, 0, 42, now, now),
            (3, "MUM-R03", 1, 1, 1, 1, 2, "active", 45, 0, 45, now, now),
            (11, "NDR-R01-Prod", 5, 3, 7, 10, 10, "active", 42, 0, 42, now, now),
            (12, "NDR-R02-Prod", 5, 3, 7, 10, 10, "active", 42, 0, 42, now, now),
            (13, "NDR-R03-Prod", 5, 3, 7, 10, 10, "active", 42, 0, 42, now, now),
            (14, "NDR-R04-Prod", 5, 3, 7, 11, 10, "active", 42, 0, 42, now, now),
            (15, "NDR-R05-Net", 5, 3, 7, 11, 10, "active", 42, 0, 42, now, now),
            (16, "NDR-R06-Stg", 5, 3, 8, 12, 12, "maintenance", 45, 0, 45, now, now),
            (17, "NDR-R07-Stg", 5, 3, 8, 12, 12, "active", 45, 0, 45, now, now),
            (18, "NDR-R08-Bkup", 6, 3, 9, 13, 13, "active", 42, 0, 42, now, now),
            (19, "NDR-R09-Bkup", 6, 3, 9, 13, 13, "active", 42, 0, 42, now, now),
        ]
        for rack_id, name, bld_id, loc_id, wing_id, floor_id, dc_id, status, height, space_used, space_avail, created, updated in racks:
            conn.execute(text("""
                INSERT INTO dcim.dcim_rack 
                (id, name, building_id, location_id, wing_id, floor_id, datacenter_id, status, height, space_used, space_available, created_at, last_updated)
                VALUES (:id, :name, :building_id, :location_id, :wing_id, :floor_id, :datacenter_id, :status, :height, :space_used, :space_available, :created_at, :last_updated)
            """), {
                "id": rack_id, "name": name, "building_id": bld_id, "location_id": loc_id, 
                "wing_id": wing_id, "floor_id": floor_id, "datacenter_id": dc_id, 
                "status": status, "height": height, "space_used": space_used, 
                "space_available": space_avail, "created_at": created, "last_updated": updated
            })
        
        # Devices
        print("  Inserting devices...")
        devices = [
            (10, "NDR-Web-01", "NDR1001", 1, 0, 0, "active", 1, 5, 3, 11, 10, 7, 10, 1, None, None, "192.168.1.10", "PO001", "Cloud Team", None, None, None, None, 1, now, now),
            (11, "NDR-Web-02", "NDR1002", 2, 0, 0, "active", 1, 5, 3, 11, 10, 7, 10, 1, None, None, "192.168.1.11", "PO002", "Cloud Team", None, None, None, None, 1, now, now),
            (12, "NDR-App-01", "NDR1003", 5, 0, 0, "active", 2, 5, 3, 11, 10, 7, 10, 2, None, None, "192.168.1.12", "PO003", "Cloud Team", None, None, None, None, 2, now, now),
            (40, "MUM-SVR-01", "MUM1001", 1, 0, 0, "active", 1, 1, 1, 1, 1, 1, 1, 1, None, None, "192.168.2.10", "PO100", "Cloud Team", None, None, None, None, 1, now, now),
            (41, "MUM-SVR-02", "MUM1002", 2, 0, 0, "active", 1, 1, 1, 1, 1, 1, 1, 1, None, None, "192.168.2.11", "PO101", "Cloud Team", None, None, None, None, 1, now, now),
        ]
        for dev_id, name, serial, pos, face_front, face_rear, status, dt_id, bld_id, loc_id, rack_id, dc_id, wing_id, floor_id, make_id, model_id, app_id, ip, po, asset_user, w_start, w_end, amc_start, amc_end, space_req, created, updated in devices:
            conn.execute(text("""
                INSERT INTO dcim.dcim_device 
                (id, name, serial_no, position, face_front, face_rear, status, devicetype_id, building_id, location_id, rack_id, dc_id, wings_id, floor_id, make_id, model_id, applications_mapped_id, ip, po_number, asset_user, warranty_start_date, warranty_end_date, amc_start_date, amc_end_date, space_required, created_at, last_updated)
                VALUES (:id, :name, :serial_no, :position, :face_front, :face_rear, :status, :devicetype_id, :building_id, :location_id, :rack_id, :dc_id, :wings_id, :floor_id, :make_id, :model_id, :applications_mapped_id, :ip, :po_number, :asset_user, :warranty_start_date, :warranty_end_date, :amc_start_date, :amc_end_date, :space_required, :created_at, :last_updated)
            """), {
                "id": dev_id, "name": name, "serial_no": serial, "position": pos,
                "face_front": face_front, "face_rear": face_rear, "status": status,
                "devicetype_id": dt_id, "building_id": bld_id, "location_id": loc_id,
                "rack_id": rack_id, "dc_id": dc_id, "wings_id": wing_id, "floor_id": floor_id,
                "make_id": make_id, "model_id": model_id, "applications_mapped_id": app_id,
                "ip": ip, "po_number": po, "asset_user": asset_user,
                "warranty_start_date": w_start, "warranty_end_date": w_end,
                "amc_start_date": amc_start, "amc_end_date": amc_end,
                "space_required": space_req, "created_at": created, "last_updated": updated
            })
        
        conn.commit()
        print("\n✅ Seed data inserted successfully!")

if __name__ == "__main__":
    seed_data()
