-- Disable substitution variable processing (& character)
SET DEFINE OFF;

------------------------------------------------------------
-- CLEAR ALL TABLES (delete in order to respect FK constraints)
------------------------------------------------------------
DELETE FROM dcim.dcim_rbac_role_sub_menu_access;
DELETE FROM dcim.dcim_sub_menu;
DELETE FROM dcim.dcim_menu;
DELETE FROM dcim.dcim_rbac_user_role;
DELETE FROM dcim.dcim_rbac_role;
DELETE FROM dcim.dcim_environment;
DELETE FROM dcim.dcim_audit_log;
DELETE FROM dcim.dcim_device;
DELETE FROM dcim.dcim_applications_mapped;
DELETE FROM dcim.dcim_asset_owner;
DELETE FROM dcim.dcim_model;
DELETE FROM dcim.dcim_device_type;
DELETE FROM dcim.dcim_make;
DELETE FROM dcim.dcim_rack;
DELETE FROM dcim.dcim_datacenter;
DELETE FROM dcim.dcim_floor;
DELETE FROM dcim.dcim_wing;
DELETE FROM dcim.dcim_building;
DELETE FROM dcim.dcim_user_location_access;
DELETE FROM dcim.dcim_location;
DELETE FROM dcim.dcim_user_token;
DELETE FROM dcim.dcim_user;

------------------------------------------------------------
-- DCIM_USER
-- Columns: id, name, email, full_name, is_active, created_at, last_login, description
------------------------------------------------------------
INSERT ALL
  INTO dcim.dcim_user (id, name, email, full_name, is_active, created_at, last_login)
    VALUES (1, 'admin', 'admin@example.com', 'System Administrator', 1, TO_TIMESTAMP('2025-11-22 23:33:36', 'YYYY-MM-DD HH24:MI:SS'), TO_TIMESTAMP('2025-11-25 10:33:55', 'YYYY-MM-DD HH24:MI:SS'))
  INTO dcim.dcim_user (id, name, email, full_name, is_active, created_at, last_login)
    VALUES (2, 'elton', 'elton@gmail.com', 'Elton Dcunha', 1, TO_TIMESTAMP('2025-11-24 09:20:45', 'YYYY-MM-DD HH24:MI:SS'), TO_TIMESTAMP('2025-11-25 02:24:36', 'YYYY-MM-DD HH24:MI:SS'))
  INTO dcim.dcim_user (id, name, email, full_name, is_active, created_at, last_login)
    VALUES (3, 'rohit', 'rohit@gmail.com', 'Rohit Patil', 1, TO_TIMESTAMP('2025-11-24 09:23:04', 'YYYY-MM-DD HH24:MI:SS'), TO_TIMESTAMP('2025-11-24 11:07:10', 'YYYY-MM-DD HH24:MI:SS'))
SELECT 1 FROM dual;
------------------------------------------------------------
-- DCIM_LOCATION
-- Columns: id, name, description
------------------------------------------------------------
INSERT ALL
  INTO dcim.dcim_location (id, name) VALUES (1, 'Mumbai')
  INTO dcim.dcim_location (id, name) VALUES (2, 'Chennai')
  INTO dcim.dcim_location (id, name) VALUES (3, 'NDR')
SELECT 1 FROM dual;

------------------------------------------------------------
-- DCIM_USER_LOCATION_ACCESS
-- Columns: id, user_id, location_id
-- Admin (id=1) → Mumbai (1), Chennai (2), NDR (3) - has access to all locations
-- Elton (id=2) → Mumbai (1), Chennai (2)
-- Rohit (id=3) → NDR (3)
------------------------------------------------------------
INSERT ALL
  INTO dcim.dcim_user_location_access (id, user_id, location_id) VALUES (1, 2, 1)
  INTO dcim.dcim_user_location_access (id, user_id, location_id) VALUES (2, 2, 2)
  INTO dcim.dcim_user_location_access (id, user_id, location_id) VALUES (3, 3, 3)
  INTO dcim.dcim_user_location_access (id, user_id, location_id) VALUES (4, 1, 1)
  INTO dcim.dcim_user_location_access (id, user_id, location_id) VALUES (5, 1, 2)
  INTO dcim.dcim_user_location_access (id, user_id, location_id) VALUES (6, 1, 3)
SELECT 1 FROM dual;

------------------------------------------------------------
-- DCIM_BUILDING
-- Columns: id, name, status, location_id, description
------------------------------------------------------------
INSERT ALL
  INTO dcim.dcim_building (id, name, status, location_id)
    VALUES (1, 'MUM-B1', 'active', 1)
  INTO dcim.dcim_building (id, name, status, location_id)
    VALUES (2, 'MUM-B2', 'active', 1)
  INTO dcim.dcim_building (id, name, status, location_id)
    VALUES (3, 'CHE-B1', 'active', 2)
  INTO dcim.dcim_building (id, name, status, location_id)
    VALUES (4, 'CHE-B2', 'active', 2)
  INTO dcim.dcim_building (id, name, status, location_id)
    VALUES (5, 'NDR-B1', 'active', 3)
  INTO dcim.dcim_building (id, name, status, location_id)
    VALUES (6, 'NDR-B2', 'active', 3)
SELECT 1 FROM dual;

------------------------------------------------------------
-- DCIM_WING
-- Columns: id, name, location_id, building_id, description
------------------------------------------------------------
INSERT ALL
  INTO dcim.dcim_wing (id, name, location_id, building_id)
    VALUES (1, 'MUM-B1-WingA', 1, 1)
  INTO dcim.dcim_wing (id, name, location_id, building_id)
    VALUES (2, 'MUM-B1-WingB', 1, 1)
  INTO dcim.dcim_wing (id, name, location_id, building_id)
    VALUES (3, 'MUM-B2-WingA', 1, 2)
  INTO dcim.dcim_wing (id, name, location_id, building_id)
    VALUES (4, 'CHE-B1-WingA', 2, 3)
  INTO dcim.dcim_wing (id, name, location_id, building_id)
    VALUES (5, 'CHE-B1-WingB', 2, 3)
  INTO dcim.dcim_wing (id, name, location_id, building_id)
    VALUES (6, 'CHE-B2-WingA', 2, 4)
  INTO dcim.dcim_wing (id, name, location_id, building_id)
    VALUES (7, 'NDR-B1-WingA', 3, 5)
  INTO dcim.dcim_wing (id, name, location_id, building_id)
    VALUES (8, 'NDR-B1-WingB', 3, 5)
  INTO dcim.dcim_wing (id, name, location_id, building_id)
    VALUES (9, 'NDR-B2-WingA', 3, 6)
  INTO dcim.dcim_wing (id, name, location_id, building_id)
    VALUES (10, 'NDR-B2-WingB', 3, 6)
SELECT 1 FROM dual;

------------------------------------------------------------
-- DCIM_FLOOR
-- Columns: id, name, location_id, building_id, wing_id, description
------------------------------------------------------------
INSERT ALL
  INTO dcim.dcim_floor (id, name, location_id, building_id, wing_id)
    VALUES (1, 'MUM-B1-WingA-Floor1', 1, 1, 1)
  INTO dcim.dcim_floor (id, name, location_id, building_id, wing_id)
    VALUES (2, 'MUM-B1-WingB-Floor1', 1, 1, 2)
  INTO dcim.dcim_floor (id, name, location_id, building_id, wing_id)
    VALUES (3, 'MUM-B2-WingA-Floor1', 1, 2, 3)
  INTO dcim.dcim_floor (id, name, location_id, building_id, wing_id)
    VALUES (4, 'CHE-B1-WingA-Floor1', 2, 3, 4)
  INTO dcim.dcim_floor (id, name, location_id, building_id, wing_id)
    VALUES (5, 'CHE-B1-WingB-Floor1', 2, 3, 5)
  INTO dcim.dcim_floor (id, name, location_id, building_id, wing_id)
    VALUES (6, 'CHE-B2-WingA-Floor1', 2, 4, 6)
  INTO dcim.dcim_floor (id, name, location_id, building_id, wing_id)
    VALUES (7, 'NDR-B1-WingA-Floor1', 3, 5, 7)
  INTO dcim.dcim_floor (id, name, location_id, building_id, wing_id)
    VALUES (8, 'NDR-B1-WingB-Floor1', 3, 5, 8)
  INTO dcim.dcim_floor (id, name, location_id, building_id, wing_id)
    VALUES (9, 'NDR-B2-WingA-Floor1', 3, 6, 9)
  INTO dcim.dcim_floor (id, name, location_id, building_id, wing_id)
    VALUES (10, 'NDR-B2-WingB-Floor1', 3, 6, 10)
SELECT 1 FROM dual;

------------------------------------------------------------
-- DCIM_DATACENTER
-- Columns: id, name, location_id, building_id, wing_id, floor_id, description
------------------------------------------------------------
INSERT ALL
  INTO dcim.dcim_datacenter (id, name, location_id, building_id, wing_id, floor_id)
    VALUES (1, 'MUM-B1-WingA-DC', 1, 1, 1, 1)
  INTO dcim.dcim_datacenter (id, name, location_id, building_id, wing_id, floor_id)
    VALUES (2, 'MUM-B1-WingB-DC', 1, 1, 2, 2)
  INTO dcim.dcim_datacenter (id, name, location_id, building_id, wing_id, floor_id)
    VALUES (3, 'MUM-B2-WingA-DC', 1, 2, 3, 3)
  INTO dcim.dcim_datacenter (id, name, location_id, building_id, wing_id, floor_id)
    VALUES (4, 'CHE-B1-WingA-DC', 2, 3, 4, 4)
  INTO dcim.dcim_datacenter (id, name, location_id, building_id, wing_id, floor_id)
    VALUES (5, 'CHE-B1-WingB-DC', 2, 3, 5, 5)
  INTO dcim.dcim_datacenter (id, name, location_id, building_id, wing_id, floor_id)
    VALUES (6, 'CHE-B2-WingA-DC', 2, 4, 6, 6)
  INTO dcim.dcim_datacenter (id, name, location_id, building_id, wing_id, floor_id)
    VALUES (7, 'NDR-B1-WingA-DC', 3, 5, 7, 7)
  INTO dcim.dcim_datacenter (id, name, location_id, building_id, wing_id, floor_id)
    VALUES (8, 'NDR-B1-WingB-DC', 3, 5, 8, 8)
  INTO dcim.dcim_datacenter (id, name, location_id, building_id, wing_id, floor_id)
    VALUES (9, 'NDR-B2-WingA-DC', 3, 6, 9, 9)
  INTO dcim.dcim_datacenter (id, name, location_id, building_id, wing_id, floor_id)
    VALUES (10, 'NDR-B2-WingB-DC', 3, 6, 10, 10)
SELECT 1 FROM dual;

------------------------------------------------------------
-- DCIM_RACK
-- Columns: id, name, building_id, location_id, wing_id, floor_id, datacenter_id, status, height, space_used, space_available, created_at, last_updated, description
------------------------------------------------------------
INSERT ALL
  INTO dcim.dcim_rack (id, name, building_id, location_id, wing_id, floor_id, datacenter_id, status, height, space_used, space_available, created_at, last_updated)
    VALUES (1, 'MUM-RACK-A1', 1, 1, 1, 1, 1, 'active', 42, 4, 38, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
  INTO dcim.dcim_rack (id, name, building_id, location_id, wing_id, floor_id, datacenter_id, status, height, space_used, space_available, created_at, last_updated)
    VALUES (2, 'MUM-RACK-A2', 1, 1, 2, 2, 2, 'active', 45, 1, 44, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
  INTO dcim.dcim_rack (id, name, building_id, location_id, wing_id, floor_id, datacenter_id, status, height, space_used, space_available, created_at, last_updated)
    VALUES (3, 'MUM-RACK-B1', 2, 1, 3, 3, 3, 'inactive', 48, 1, 47, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
  INTO dcim.dcim_rack (id, name, building_id, location_id, wing_id, floor_id, datacenter_id, status, height, space_used, space_available, created_at, last_updated)
    VALUES (4, 'CHE-RACK-A1', 3, 2, 4, 4, 4, 'active', 42, 2, 40, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
  INTO dcim.dcim_rack (id, name, building_id, location_id, wing_id, floor_id, datacenter_id, status, height, space_used, space_available, created_at, last_updated)
    VALUES (5, 'CHE-RACK-A2', 3, 2, 5, 5, 5, 'maintenance', 46, 2, 44, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
  INTO dcim.dcim_rack (id, name, building_id, location_id, wing_id, floor_id, datacenter_id, status, height, space_used, space_available, created_at, last_updated)
    VALUES (6, 'CHE-RACK-B1', 4, 2, 6, 6, 6, 'active', 40, 1, 39, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
  INTO dcim.dcim_rack (id, name, building_id, location_id, wing_id, floor_id, datacenter_id, status, height, space_used, space_available, created_at, last_updated)
    VALUES (7, 'NDR-RACK-A1', 5, 3, 7, 7, 7, 'active', 44, 1, 43, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
  INTO dcim.dcim_rack (id, name, building_id, location_id, wing_id, floor_id, datacenter_id, status, height, space_used, space_available, created_at, last_updated)
    VALUES (8, 'NDR-RACK-A2', 5, 3, 8, 8, 8, 'inactive', 47, 1, 46, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
  INTO dcim.dcim_rack (id, name, building_id, location_id, wing_id, floor_id, datacenter_id, status, height, space_used, space_available, created_at, last_updated)
    VALUES (9, 'NDR-RACK-B1', 6, 3, 9, 9, 9, 'active', 42, 1, 41, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
  INTO dcim.dcim_rack (id, name, building_id, location_id, wing_id, floor_id, datacenter_id, status, height, space_used, space_available, created_at, last_updated)
    VALUES (10, 'NDR-RACK-B2', 6, 3, 10, 10, 10, 'active', 45, 0, 45, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
SELECT 1 FROM dual;

------------------------------------------------------------
-- DCIM_MAKE
-- Columns: id, name, description
------------------------------------------------------------
INSERT ALL
  INTO dcim.dcim_make (id, name) VALUES (1, 'Hewlett Packard Enterprise')
  INTO dcim.dcim_make (id, name) VALUES (2, 'Dell Technologies')
  INTO dcim.dcim_make (id, name) VALUES (3, 'Cisco Systems')
  INTO dcim.dcim_make (id, name) VALUES (4, 'Palo Alto Networks')
  INTO dcim.dcim_make (id, name) VALUES (5, 'Juniper Networks')
  INTO dcim.dcim_make (id, name) VALUES (6, 'Lenovo')
  INTO dcim.dcim_make (id, name) VALUES (7, 'SuperMicro')
  INTO dcim.dcim_make (id, name) VALUES (8, 'Fortinet')
  INTO dcim.dcim_make (id, name) VALUES (9, 'Arista Networks')
  INTO dcim.dcim_make (id, name) VALUES (10, 'IBM')
SELECT 1 FROM dual;

------------------------------------------------------------
-- DCIM_DEVICE_TYPE
-- Columns: id, name, make_id, description
-- NOTE: Must be inserted before DCIM_MODEL since models reference device_type_id
------------------------------------------------------------
INSERT ALL
  INTO dcim.dcim_device_type (id, name, make_id)
    VALUES (1, 'HP ProLiant DL380 Gen10', 1)
  INTO dcim.dcim_device_type (id, name, make_id)
    VALUES (2, 'Dell PowerEdge R740', 2)
  INTO dcim.dcim_device_type (id, name, make_id)
    VALUES (3, 'Cisco Catalyst 9300 Switch', 3)
  INTO dcim.dcim_device_type (id, name, make_id)
    VALUES (4, 'Cisco Nexus 9000 Switch', 3)
  INTO dcim.dcim_device_type (id, name, make_id)
    VALUES (5, 'Palo Alto PA-3220 Firewall', 4)
  INTO dcim.dcim_device_type (id, name, make_id)
    VALUES (6, 'Juniper MX480 Router', 5)
  INTO dcim.dcim_device_type (id, name, make_id)
    VALUES (7, 'Lenovo ThinkSystem SR650', 6)
  INTO dcim.dcim_device_type (id, name, make_id)
    VALUES (8, 'SuperMicro SuperServer 6029P', 7)
  INTO dcim.dcim_device_type (id, name, make_id)
    VALUES (9, 'Fortinet FortiGate 100F', 8)
  INTO dcim.dcim_device_type (id, name, make_id)
    VALUES (10, 'Arista 7050X3 Series Switch', 9)
  INTO dcim.dcim_device_type (id, name, make_id)
    VALUES (11, 'IBM Power System S922 Server', 10)
  INTO dcim.dcim_device_type (id, name, make_id)
    VALUES (12, 'HPE ProLiant DL380 Gen11 Server', 1)
  INTO dcim.dcim_device_type (id, name, make_id)
    VALUES (13, 'Dell PowerEdge R750 Server', 2)
  INTO dcim.dcim_device_type (id, name, make_id)
    VALUES (14, 'Cisco Catalyst 9500 Switch', 3)
  INTO dcim.dcim_device_type (id, name, make_id)
    VALUES (15, 'Juniper EX4300 Switch', 5)
  INTO dcim.dcim_device_type (id, name, make_id)
    VALUES (16, 'HPE ProLiant DL360 Gen11', 1)
  INTO dcim.dcim_device_type (id, name, make_id)
    VALUES (17, 'Dell PowerEdge R640 Server', 2)
  INTO dcim.dcim_device_type (id, name, make_id)
    VALUES (18, 'Cisco Nexus 9500 Switch', 3)
  INTO dcim.dcim_device_type (id, name, make_id)
    VALUES (19, 'Palo Alto PA-3250 Firewall', 4)
  INTO dcim.dcim_device_type (id, name, make_id)
    VALUES (20, 'Fortinet FortiGate 200F', 8)
SELECT 1 FROM dual;

------------------------------------------------------------
-- DCIM_MODEL (formerly DCIM_MODULE)
-- Columns: id, name, make_id, device_type_id, height, description, front_image_path, rear_image_path
------------------------------------------------------------
INSERT ALL
  INTO dcim.dcim_model (id, name, make_id, device_type_id, height) VALUES (1, 'HPE ProLiant DL360 Gen10', 1, 16, 1)
  INTO dcim.dcim_model (id, name, make_id, device_type_id, height) VALUES (2, 'Dell PowerEdge R740', 2, 2, 2)
  INTO dcim.dcim_model (id, name, make_id, device_type_id, height) VALUES (3, 'Cisco Catalyst 9300', 3, 3, 1)
  INTO dcim.dcim_model (id, name, make_id, device_type_id, height) VALUES (4, 'Cisco Nexus 9000', 3, 4, 2)
  INTO dcim.dcim_model (id, name, make_id, device_type_id, height) VALUES (5, 'Palo Alto PA-3220', 4, 5, 1)
  INTO dcim.dcim_model (id, name, make_id, device_type_id, height) VALUES (6, 'Juniper SRX345', 5, 6, 1)
  INTO dcim.dcim_model (id, name, make_id, device_type_id, height) VALUES (7, 'Lenovo ThinkSystem SR650', 6, 7, 2)
  INTO dcim.dcim_model (id, name, make_id, device_type_id, height) VALUES (8, 'SuperMicro SYS-6029P', 7, 8, 1)
  INTO dcim.dcim_model (id, name, make_id, device_type_id, height) VALUES (9, 'Fortinet FortiGate 100F', 8, 9, 1)
  INTO dcim.dcim_model (id, name, make_id, device_type_id, height) VALUES (10, 'Arista 7050SX3', 9, 10, 1)
  INTO dcim.dcim_model (id, name, make_id, device_type_id, height) VALUES (11, 'IBM Power System S922', 10, 11, 4)
  INTO dcim.dcim_model (id, name, make_id, device_type_id, height) VALUES (12, 'HPE ProLiant DL380 Gen11', 1, 12, 2)
  INTO dcim.dcim_model (id, name, make_id, device_type_id, height) VALUES (13, 'Dell PowerEdge R750', 2, 13, 2)
  INTO dcim.dcim_model (id, name, make_id, device_type_id, height) VALUES (14, 'Cisco Catalyst 9500', 3, 14, 2)
  INTO dcim.dcim_model (id, name, make_id, device_type_id, height) VALUES (15, 'Juniper EX4300', 5, 15, 1)
SELECT 1 FROM dual;

------------------------------------------------------------
-- DCIM_ASSET_OWNER
-- Columns: id, name, location_id, description
------------------------------------------------------------
INSERT ALL
  INTO dcim.dcim_asset_owner (id, name, location_id) VALUES (1, 'Cloud Infrastructure Team', 1)
  INTO dcim.dcim_asset_owner (id, name, location_id) VALUES (2, 'Network Operations Team', 1)
  INTO dcim.dcim_asset_owner (id, name, location_id) VALUES (3, 'Data Center Facilities', 2)
  INTO dcim.dcim_asset_owner (id, name, location_id) VALUES (4, 'Security Operations Group', 2)
  INTO dcim.dcim_asset_owner (id, name, location_id) VALUES (5, 'DevOps Engineering', 3)
  INTO dcim.dcim_asset_owner (id, name, location_id) VALUES (6, 'Platform Services Team', 3)
  INTO dcim.dcim_asset_owner (id, name, location_id) VALUES (7, 'Application Support Team', 1)
  INTO dcim.dcim_asset_owner (id, name, location_id) VALUES (8, 'Database Administration Team', 2)
  INTO dcim.dcim_asset_owner (id, name, location_id) VALUES (9, 'AI/ML Research Group', 3)
  INTO dcim.dcim_asset_owner (id, name, location_id) VALUES (10, 'Backup & Recovery Team', 1)
SELECT 1 FROM dual;

------------------------------------------------------------
-- DCIM_APPLICATIONS_MAPPED
-- Columns: id, name, asset_owner_id, description
------------------------------------------------------------
INSERT ALL
  INTO dcim.dcim_applications_mapped (id, name, asset_owner_id)
    VALUES (1, 'Billing System', 1)
  INTO dcim.dcim_applications_mapped (id, name, asset_owner_id)
    VALUES (2, 'Customer Portal', 2)
  INTO dcim.dcim_applications_mapped (id, name, asset_owner_id)
    VALUES (3, 'Inventory Management', 3)
  INTO dcim.dcim_applications_mapped (id, name, asset_owner_id)
    VALUES (4, 'Monitoring Service', 4)
  INTO dcim.dcim_applications_mapped (id, name, asset_owner_id)
    VALUES (5, 'Alerting Engine', 5)
  INTO dcim.dcim_applications_mapped (id, name, asset_owner_id)
    VALUES (6, 'DevOps Pipeline', 6)
  INTO dcim.dcim_applications_mapped (id, name, asset_owner_id)
    VALUES (7, 'Data Warehouse', 7)
  INTO dcim.dcim_applications_mapped (id, name, asset_owner_id)
    VALUES (8, 'Analytics Dashboard', 8)
  INTO dcim.dcim_applications_mapped (id, name, asset_owner_id)
    VALUES (9, 'Backup Scheduler', 9)
  INTO dcim.dcim_applications_mapped (id, name, asset_owner_id)
    VALUES (10, 'ML Inference Engine', 10)
SELECT 1 FROM dual;

------------------------------------------------------------
-- DCIM_DEVICE
-- Columns: id, name, serial_no, position, face_front, face_rear, status, devicetype_id, building_id, location_id, 
--          rack_id, dc_id, wings_id, floor_id, make_id, ip, po_number, asset_user, 
--          applications_mapped_id, warranty_start_date, warranty_end_date, amc_start_date, 
--          amc_end_date, space_required, created_at, last_updated, description
------------------------------------------------------------
INSERT ALL
  INTO dcim.dcim_device (id, name, serial_no, position, face_front, face_rear, status, devicetype_id, building_id, location_id, rack_id, dc_id, wings_id, floor_id, make_id, ip, po_number, asset_user, applications_mapped_id, warranty_start_date, warranty_end_date, amc_start_date, amc_end_date, space_required, created_at, last_updated)
    VALUES (1, 'Server-HP-01', 'SNHP001', 10, 1, 0, 'active', 1, 1, 1, 1, 1, 1, 1, 1, '10.0.0.11', 'PO-1001', 'in use', 1, TO_DATE('2024-01-01','YYYY-MM-DD'), TO_DATE('2027-01-01','YYYY-MM-DD'), TO_DATE('2024-01-01','YYYY-MM-DD'), TO_DATE('2025-01-01','YYYY-MM-DD'), 2, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
  INTO dcim.dcim_device (id, name, serial_no, position, face_front, face_rear, status, devicetype_id, building_id, location_id, rack_id, dc_id, wings_id, floor_id, make_id, ip, po_number, asset_user, applications_mapped_id, warranty_start_date, warranty_end_date, amc_start_date, amc_end_date, space_required, created_at, last_updated)
    VALUES (2, 'Server-HP-02', 'SNHP002', 12, 1, 0, 'active', 1, 1, 1, 1, 1, 1, 1, 1, '10.0.0.12', 'PO-1002', 'in use', 1, TO_DATE('2024-02-01','YYYY-MM-DD'), TO_DATE('2027-02-01','YYYY-MM-DD'), TO_DATE('2024-02-01','YYYY-MM-DD'), TO_DATE('2025-02-01','YYYY-MM-DD'), 2, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
  INTO dcim.dcim_device (id, name, serial_no, position, face_front, face_rear, status, devicetype_id, building_id, location_id, rack_id, dc_id, wings_id, floor_id, make_id, ip, po_number, asset_user, applications_mapped_id, warranty_start_date, warranty_end_date, amc_start_date, amc_end_date, space_required, created_at, last_updated)
    VALUES (3, 'Cisco-Switch-01', 'SNCISCO001', 5, 1, 0, 'active', 3, 1, 1, 2, 2, 2, 2, 3, '10.0.1.10', 'PO-2001', 'in use', 2, TO_DATE('2023-05-01','YYYY-MM-DD'), TO_DATE('2026-05-01','YYYY-MM-DD'), TO_DATE('2023-05-01','YYYY-MM-DD'), TO_DATE('2024-05-01','YYYY-MM-DD'), 1, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
  INTO dcim.dcim_device (id, name, serial_no, position, face_front, face_rear, status, devicetype_id, building_id, location_id, rack_id, dc_id, wings_id, floor_id, make_id, ip, po_number, asset_user, applications_mapped_id, warranty_start_date, warranty_end_date, amc_start_date, amc_end_date, space_required, created_at, last_updated)
    VALUES (4, 'Cisco-Switch-02', 'SNCISCO002', 7, 1, 0, 'active', 3, 2, 1, 3, 3, 3, 3, 3, '10.0.1.11', 'PO-2002', 'in use', 2, TO_DATE('2023-06-01','YYYY-MM-DD'), TO_DATE('2026-06-01','YYYY-MM-DD'), TO_DATE('2023-06-01','YYYY-MM-DD'), TO_DATE('2024-06-01','YYYY-MM-DD'), 1, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
  INTO dcim.dcim_device (id, name, serial_no, position, face_front, face_rear, status, devicetype_id, building_id, location_id, rack_id, dc_id, wings_id, floor_id, make_id, ip, po_number, asset_user, applications_mapped_id, warranty_start_date, warranty_end_date, amc_start_date, amc_end_date, space_required, created_at, last_updated)
    VALUES (5, 'Dell-Server-01', 'SND001', 20, 0, 1, 'inactive', 2, 3, 2, 4, 4, 4, 4, 2, '10.0.2.20', 'PO-3001', 'instock', NULL, NULL, NULL, NULL, NULL, 2, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
  INTO dcim.dcim_device (id, name, serial_no, position, face_front, face_rear, status, devicetype_id, building_id, location_id, rack_id, dc_id, wings_id, floor_id, make_id, ip, po_number, asset_user, applications_mapped_id, warranty_start_date, warranty_end_date, amc_start_date, amc_end_date, space_required, created_at, last_updated)
    VALUES (6, 'Dell-Server-02', 'SND002', 22, 0, 1, 'active', 2, 3, 2, 5, 5, 5, 5, 2, '10.0.2.21', 'PO-3002', 'in use', NULL, TO_DATE('2024-03-15','YYYY-MM-DD'), TO_DATE('2027-03-15','YYYY-MM-DD'), TO_DATE('2024-03-15','YYYY-MM-DD'), TO_DATE('2025-03-15','YYYY-MM-DD'), 2, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
  INTO dcim.dcim_device (id, name, serial_no, position, face_front, face_rear, status, devicetype_id, building_id, location_id, rack_id, dc_id, wings_id, floor_id, make_id, ip, po_number, asset_user, applications_mapped_id, warranty_start_date, warranty_end_date, amc_start_date, amc_end_date, space_required, created_at, last_updated)
    VALUES (7, 'Palo-Alto-FW-01', 'SNPA001', 3, 1, 0, 'active', 5, 4, 2, 6, 6, 6, 6, 4, '10.0.3.1', 'PO-4001', 'in use', 3, TO_DATE('2023-10-01','YYYY-MM-DD'), TO_DATE('2026-10-01','YYYY-MM-DD'), TO_DATE('2023-10-01','YYYY-MM-DD'), TO_DATE('2024-10-01','YYYY-MM-DD'), 1, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
  INTO dcim.dcim_device (id, name, serial_no, position, face_front, face_rear, status, devicetype_id, building_id, location_id, rack_id, dc_id, wings_id, floor_id, make_id, ip, po_number, asset_user, applications_mapped_id, warranty_start_date, warranty_end_date, amc_start_date, amc_end_date, space_required, created_at, last_updated)
    VALUES (8, 'Palo-Alto-FW-02', 'SNPA002', 4, 1, 0, 'maintenance', 5, 5, 3, 7, 7, 7, 7, 4, '10.0.3.2', 'PO-4002', 'na', 3, TO_DATE('2023-11-01','YYYY-MM-DD'), TO_DATE('2026-11-01','YYYY-MM-DD'), TO_DATE('2023-11-01','YYYY-MM-DD'), TO_DATE('2024-11-01','YYYY-MM-DD'), 1, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
  INTO dcim.dcim_device (id, name, serial_no, position, face_front, face_rear, status, devicetype_id, building_id, location_id, rack_id, dc_id, wings_id, floor_id, make_id, ip, po_number, asset_user, applications_mapped_id, warranty_start_date, warranty_end_date, amc_start_date, amc_end_date, space_required, created_at, last_updated)
    VALUES (9, 'Ubuntu-VM-Host-01', 'VMHOST001', NULL, 1, 0, 'active', NULL, 5, 3, 8, 8, 8, 8, NULL, '10.0.4.10', 'PO-5001', 'in use', 4, TO_DATE('2024-05-10','YYYY-MM-DD'), TO_DATE('2027-05-10','YYYY-MM-DD'), TO_DATE('2024-05-10','YYYY-MM-DD'), TO_DATE('2025-05-10','YYYY-MM-DD'), 0, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
  INTO dcim.dcim_device (id, name, serial_no, position, face_front, face_rear, status, devicetype_id, building_id, location_id, rack_id, dc_id, wings_id, floor_id, make_id, ip, po_number, asset_user, applications_mapped_id, warranty_start_date, warranty_end_date, amc_start_date, amc_end_date, space_required, created_at, last_updated)
    VALUES (10, 'Ubuntu-VM-Host-02', 'VMHOST002', NULL, 1, 0, 'active', NULL, 6, 3, 9, 9, 9, 9, NULL, '10.0.4.11', 'PO-5002', 'instock', 4, NULL, NULL, NULL, NULL, 0, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
SELECT 1 FROM dual;

------------------------------------------------------------
-- DCIM_AUDIT_LOG
-- Columns: id, time, user_id, action, type, object_id, message, description
------------------------------------------------------------
-- INSERT ALL
--   INTO dcim.dcim_audit_log (id, time, user_id, action, type, object_id, message)
--     VALUES (1, TO_TIMESTAMP('2025-11-20 10:00:00', 'YYYY-MM-DD HH24:MI:SS'), 1, 'CREATE', 'dcim_building', 101, 'Building BLOCK-A created successfully.')
--   INTO dcim.dcim_audit_log (id, time, user_id, action, type, object_id, message)
--     VALUES (2, TO_TIMESTAMP('2025-11-20 10:15:00', 'YYYY-MM-DD HH24:MI:SS'), 1, 'UPDATE', 'dcim_location', 5, 'Updated location description.')
--   INTO dcim.dcim_audit_log (id, time, user_id, action, type, object_id, message)
--     VALUES (3, TO_TIMESTAMP('2025-11-20 11:00:00', 'YYYY-MM-DD HH24:MI:SS'), 2, 'CREATE', 'dcim_rack', 2001, 'Rack RACK-01 added to BLOCK-A.')
--   INTO dcim.dcim_audit_log (id, time, user_id, action, type, object_id, message)
--     VALUES (4, TO_TIMESTAMP('2025-11-20 11:30:00', 'YYYY-MM-DD HH24:MI:SS'), 3, 'DELETE', 'dcim_device', 501, 'Device was removed from rack due to decommission.')
--   INTO dcim.dcim_audit_log (id, time, user_id, action, type, object_id, message)
--     VALUES (5, TO_TIMESTAMP('2025-11-20 12:00:00', 'YYYY-MM-DD HH24:MI:SS'), 1, 'LOGIN', 'auth', NULL, 'User admin logged in.')
--   INTO dcim.dcim_audit_log (id, time, user_id, action, type, object_id, message)
--     VALUES (6, TO_TIMESTAMP('2025-11-20 13:00:00', 'YYYY-MM-DD HH24:MI:SS'), NULL, 'SYSTEM', 'scheduler', NULL, 'Daily audit cleanup executed.')
--   INTO dcim.dcim_audit_log (id, time, user_id, action, type, object_id, message)
--     VALUES (7, TO_TIMESTAMP('2025-11-20 14:00:00', 'YYYY-MM-DD HH24:MI:SS'), 2, 'UPDATE', 'dcim_device', 550, 'Updated device status to active.')
--   INTO dcim.dcim_audit_log (id, time, user_id, action, type, object_id, message)
--     VALUES (8, TO_TIMESTAMP('2025-11-20 14:30:00', 'YYYY-MM-DD HH24:MI:SS'), 3, 'VIEW', 'dcim_audit_log', NULL, 'Viewed audit log history.')
--   INTO dcim.dcim_audit_log (id, time, user_id, action, type, object_id, message)
--     VALUES (9, TO_TIMESTAMP('2025-11-20 15:00:00', 'YYYY-MM-DD HH24:MI:SS'), 1, 'CREATE', 'dcim_datacenter', 301, 'Created DC1 datacenter under BLOCK-A Level 1.')
--   INTO dcim.dcim_audit_log (id, time, user_id, action, type, object_id, message)
--     VALUES (10, TO_TIMESTAMP('2025-11-20 15:30:00', 'YYYY-MM-DD HH24:MI:SS'), 2, 'UPDATE', 'dcim_rack', 2001, 'Updated rack height from 42U to 45U.')
-- SELECT 1 FROM dual;

------------------------------------------------------------
-- DCIM_ENVIRONMENT
-- Columns: id, name, env_code, description
------------------------------------------------------------
INSERT ALL
  INTO dcim.dcim_environment (id, name, env_code) VALUES (1, 'Production', 'PROD')
  INTO dcim.dcim_environment (id, name, env_code) VALUES (2, 'Staging', 'STG')
  INTO dcim.dcim_environment (id, name, env_code) VALUES (3, 'Development', 'DEV')
  INTO dcim.dcim_environment (id, name, env_code) VALUES (4, 'Testing', 'TEST')
  INTO dcim.dcim_environment (id, name, env_code) VALUES (5, 'Quality Assurance', 'QA')
  INTO dcim.dcim_environment (id, name, env_code) VALUES (6, 'User Acceptance Testing', 'UAT')
  INTO dcim.dcim_environment (id, name, env_code) VALUES (7, 'Disaster Recovery', 'DR')
  INTO dcim.dcim_environment (id, name, env_code) VALUES (8, 'Pre-Production', 'PREPROD')
  INTO dcim.dcim_environment (id, name, env_code) VALUES (9, 'Sandbox', 'SBX')
  INTO dcim.dcim_environment (id, name, env_code) VALUES (10, 'Integration', 'INT')
SELECT 1 FROM dual;

------------------------------------------------------------
-- DCIM_RBAC_ROLE
-- Columns: id, name, code, is_active, description
------------------------------------------------------------
INSERT ALL
  INTO dcim.dcim_rbac_role (id, name, code, is_active)
    VALUES (1, 'Administrator', 'ADMIN', 1)
  INTO dcim.dcim_rbac_role (id, name, code, is_active)
    VALUES (2, 'Viewer', 'VIEWER', 1)
  INTO dcim.dcim_rbac_role (id, name, code, is_active)
    VALUES (3, 'Editor', 'EDITOR', 1)
SELECT 1 FROM dual;

------------------------------------------------------------
-- DCIM_RBAC_USER_ROLE
-- Columns: id, user_id, role_id, description
------------------------------------------------------------
INSERT ALL
  INTO dcim.dcim_rbac_user_role (id, user_id, role_id) VALUES (1, 1, 1)
  INTO dcim.dcim_rbac_user_role (id, user_id, role_id) VALUES (2, 2, 2)
  INTO dcim.dcim_rbac_user_role (id, user_id, role_id) VALUES (3, 3, 3)
SELECT 1 FROM dual;

------------------------------------------------------------
-- DCIM_MENU (formerly DCIM_MODULE)
-- Columns: id, header_name, icon, code, sort_order, is_active, description
------------------------------------------------------------
INSERT ALL
  INTO dcim.dcim_menu (id, header_name, icon, code, sort_order, is_active)
    VALUES (1, 'Organization', 'organization3.png', 'ORG', 1, 1)
  INTO dcim.dcim_menu (id, header_name, icon, code, sort_order, is_active)
    VALUES (2, 'Server Farm', 'rack1.png', 'RACK', 2, 1)
  INTO dcim.dcim_menu (id, header_name, icon, code, sort_order, is_active)
    VALUES (3, 'Stock Room', 'device1.png', 'DEVICE', 3, 1)
SELECT 1 FROM dual;

------------------------------------------------------------
-- DCIM_SUB_MENU (formerly DCIM_SUBMODULE)
-- Columns: id, menu_id, display_name, page_url, icon, code, sort_order, is_active, description
------------------------------------------------------------
INSERT ALL
  INTO dcim.dcim_sub_menu (id, menu_id, display_name, page_url, icon, code, sort_order, is_active)
    VALUES (1, 1, 'Locations', 'Organization/Locations', '', 'ORG_LOC', 1, 0)
  INTO dcim.dcim_sub_menu (id, menu_id, display_name, page_url, icon, code, sort_order, is_active)
    VALUES (2, 1, 'Buildings', 'Organization/Buildings', '', 'ORG_BUILD', 2, 1)
  INTO dcim.dcim_sub_menu (id, menu_id, display_name, page_url, icon, code, sort_order, is_active)
    VALUES (3, 2, 'Racks', 'ServerFarm/Racks', '', 'LIST_RACKS', 1, 1)
  INTO dcim.dcim_sub_menu (id, menu_id, display_name, page_url, icon, code, sort_order, is_active)
    VALUES (4, 3, 'Devices', 'StockRoom/Devices', '', 'LIST_DEVICES', 1, 1)
  INTO dcim.dcim_sub_menu (id, menu_id, display_name, page_url, icon, code, sort_order, is_active)
    VALUES (5, 3, 'Device Types', 'StockRoom/DeviceTypes', '', 'LIST_DEVICES_TYPES', 2, 1)
  INTO dcim.dcim_sub_menu (id, menu_id, display_name, page_url, icon, code, sort_order, is_active)
    VALUES (6, 3, 'Models', 'StockRoom/Models', '', 'LIST_MODELS', 3, 1)
  INTO dcim.dcim_sub_menu (id, menu_id, display_name, page_url, icon, code, sort_order, is_active)
    VALUES (7, 3, 'Make', 'StockRoom/Make', '', 'LIST_MANU', 4, 1)
SELECT 1 FROM dual;

------------------------------------------------------------
-- DCIM_RBAC_ROLE_SUB_MENU_ACCESS (formerly DCIM_RBAC_ROLE_SUBMODULE_ACCESS)
-- Columns: role_id, sub_menu_id, can_view, description
-- NOTE: Only references existing sub_menu_id values (1-7)
------------------------------------------------------------
INSERT ALL
  INTO dcim.dcim_rbac_role_sub_menu_access (role_id, sub_menu_id, can_view) VALUES (1, 1, 1)
  INTO dcim.dcim_rbac_role_sub_menu_access (role_id, sub_menu_id, can_view) VALUES (1, 2, 1)
  INTO dcim.dcim_rbac_role_sub_menu_access (role_id, sub_menu_id, can_view) VALUES (1, 3, 1)
  INTO dcim.dcim_rbac_role_sub_menu_access (role_id, sub_menu_id, can_view) VALUES (1, 4, 1)
  INTO dcim.dcim_rbac_role_sub_menu_access (role_id, sub_menu_id, can_view) VALUES (1, 5, 1)
  INTO dcim.dcim_rbac_role_sub_menu_access (role_id, sub_menu_id, can_view) VALUES (1, 6, 1)
  INTO dcim.dcim_rbac_role_sub_menu_access (role_id, sub_menu_id, can_view) VALUES (1, 7, 1)
  INTO dcim.dcim_rbac_role_sub_menu_access (role_id, sub_menu_id, can_view) VALUES (2, 1, 1)
  INTO dcim.dcim_rbac_role_sub_menu_access (role_id, sub_menu_id, can_view) VALUES (2, 2, 1)
  INTO dcim.dcim_rbac_role_sub_menu_access (role_id, sub_menu_id, can_view) VALUES (3, 3, 1)
  INTO dcim.dcim_rbac_role_sub_menu_access (role_id, sub_menu_id, can_view) VALUES (3, 4, 1)
SELECT 1 FROM dual;

------------------------------------------------------------
-- RESET SEQUENCES TO NEXT AVAILABLE ID
-- This ensures auto-increment continues after seeded data
------------------------------------------------------------
-- Drop and recreate sequences with correct start values
-- dcim_user (max id = 3)
DROP SEQUENCE dcim.dcim_user_seq;
CREATE SEQUENCE dcim.dcim_user_seq START WITH 4 INCREMENT BY 1;

-- dcim_user_token (no data seeded, start with 1)
DROP SEQUENCE dcim.dcim_user_token_seq;
CREATE SEQUENCE dcim.dcim_user_token_seq START WITH 1 INCREMENT BY 1;

-- dcim_location (max id = 3)
DROP SEQUENCE dcim.dcim_location_seq;
CREATE SEQUENCE dcim.dcim_location_seq START WITH 4 INCREMENT BY 1;

-- dcim_building (max id = 6)
DROP SEQUENCE dcim.dcim_building_seq;
CREATE SEQUENCE dcim.dcim_building_seq START WITH 7 INCREMENT BY 1;

-- dcim_wing (max id = 10)
DROP SEQUENCE dcim.dcim_wing_seq;
CREATE SEQUENCE dcim.dcim_wing_seq START WITH 11 INCREMENT BY 1;

-- dcim_floor (max id = 10)
DROP SEQUENCE dcim.dcim_floor_seq;
CREATE SEQUENCE dcim.dcim_floor_seq START WITH 11 INCREMENT BY 1;

-- dcim_datacenter (max id = 10)
DROP SEQUENCE dcim.dcim_datacenter_seq;
CREATE SEQUENCE dcim.dcim_datacenter_seq START WITH 11 INCREMENT BY 1;

-- dcim_rack (max id = 10)
DROP SEQUENCE dcim.dcim_rack_seq;
CREATE SEQUENCE dcim.dcim_rack_seq START WITH 11 INCREMENT BY 1;

-- dcim_make (max id = 10)
DROP SEQUENCE dcim.dcim_make_seq;
CREATE SEQUENCE dcim.dcim_make_seq START WITH 11 INCREMENT BY 1;

-- dcim_model (max id = 15) - formerly dcim_module
DROP SEQUENCE dcim.dcim_model_seq;
CREATE SEQUENCE dcim.dcim_model_seq START WITH 16 INCREMENT BY 1;

-- dcim_device_type (max id = 20)
DROP SEQUENCE dcim.dcim_device_type_seq;
CREATE SEQUENCE dcim.dcim_device_type_seq START WITH 21 INCREMENT BY 1;

-- dcim_asset_owner (max id = 10)
DROP SEQUENCE dcim.dcim_asset_owner_seq;
CREATE SEQUENCE dcim.dcim_asset_owner_seq START WITH 11 INCREMENT BY 1;

-- dcim_applications_mapped (max id = 10)
DROP SEQUENCE dcim.dcim_applications_mapped_seq;
CREATE SEQUENCE dcim.dcim_applications_mapped_seq START WITH 11 INCREMENT BY 1;

-- dcim_device (max id = 10)
DROP SEQUENCE dcim.dcim_device_seq;
CREATE SEQUENCE dcim.dcim_device_seq START WITH 11 INCREMENT BY 1;

-- dcim_audit_log (no data seeded, start with 1)
DROP SEQUENCE dcim.dcim_audit_log_seq;
CREATE SEQUENCE dcim.dcim_audit_log_seq START WITH 1 INCREMENT BY 1;

-- dcim_environment (max id = 10)
DROP SEQUENCE dcim.dcim_environment_seq;
CREATE SEQUENCE dcim.dcim_environment_seq START WITH 11 INCREMENT BY 1;

-- dcim_rbac_role (max id = 3)
DROP SEQUENCE dcim.dcim_rbac_role_seq;
CREATE SEQUENCE dcim.dcim_rbac_role_seq START WITH 4 INCREMENT BY 1;

-- dcim_rbac_user_role (max id = 3)
DROP SEQUENCE dcim.dcim_rbac_user_role_seq;
CREATE SEQUENCE dcim.dcim_rbac_user_role_seq START WITH 4 INCREMENT BY 1;

-- dcim_menu (max id = 3) - formerly dcim_module
DROP SEQUENCE dcim.dcim_menu_seq;
CREATE SEQUENCE dcim.dcim_menu_seq START WITH 4 INCREMENT BY 1;

-- dcim_sub_menu (max id = 7) - formerly dcim_submodule
DROP SEQUENCE dcim.dcim_sub_menu_seq;
CREATE SEQUENCE dcim.dcim_sub_menu_seq START WITH 8 INCREMENT BY 1;

-- dcim_user_location_access (max id = 6)
DROP SEQUENCE dcim.dcim_user_location_access_seq;
CREATE SEQUENCE dcim.dcim_user_location_access_seq START WITH 7 INCREMENT BY 1;

------------------------------------------------------------
-- COMMIT ALL CHANGES
------------------------------------------------------------
COMMIT;

-- Re-enable define for future scripts
SET DEFINE ON;
