# DCIM Database Commands Reference

This document provides a reference for **raw SQL commands** to interact with the DCIM database. It includes templates for **Inserting**, **Updating**, **Deleting**, and **Querying** data for all tables defined in the application.

> **⚠️ IMPORTANT**:
> - These commands are based on the latest **FastAPI Models** (`dcim_backend_fastapi/app/models`).
> - The database schema in usage should be managed via **Alembic Migrations**.
> - SQL syntax below is generally compatible with **Oracle SQL** (as used in the project) and standard SQL.
> - Adjust schema prefixes (e.g., `DCIM.`) as per your deployment (e.g., `DCIM_USER.` is used in some scripts).

---

## 📋 Table of Contents

- [1. Dependency Hierarchy](#1-dependency-hierarchy-order-of-insertion)
- [2. Versioning](#2-versioning)
- [3. Core Infrastructure](#3-core-infrastructure)
  - [Locations (`dcim_location`)](#locations-dcim_location)
  - [Buildings (`dcim_building`)](#buildings-dcim_building)
  - [Wings (`dcim_wing`)](#wings-dcim_wing)
  - [Floors (`dcim_floor`)](#floors-dcim_floor)
  - [Datacenters (`dcim_datacenter`)](#datacenters-dcim_datacenter)
- [4. Assets & Inventory](#4-assets--inventory)
  - [Racks (`dcim_rack`)](#racks-dcim_rack)
  - [Devices (`dcim_device`)](#devices-dcim_device)
  - [Device Types (`dcim_device_type`)](#device-types-dcim_device_type)
  - [Makes (`dcim_make`)](#makes-dcim_make)
  - [Models (`dcim_model`)](#models-dcim_model)
  - [Asset Owners (`dcim_asset_owner`)](#asset-owners-dcim_asset_owner)
  - [Applications Mapped (`dcim_applications_mapped`)](#applications-mapped-dcim_applications_mapped)
  - [Environments (`dcim_environment`)](#environments-dcim_environment)
- [5. Authentication & RBAC](#5-authentication--rbac)
  - [Users (`dcim_user`)](#users-dcim_user)
  - [Tokens (`dcim_user_token`)](#tokens-dcim_user_token)
  - [Roles (`dcim_rbac_role`)](#roles-dcim_rbac_role)
  - [User Roles (`dcim_rbac_user_role`)](#user-roles-dcim_rbac_user_role)
  - [Menus (`dcim_menu`)](#menus-dcim_menu)
  - [Sub Menus (`dcim_sub_menu`)](#sub-menus-dcim_sub_menu)
  - [Role Access (`dcim_rbac_role_sub_menu_access`)](#role-access-dcim_rbac_role_sub_menu_access)
  - [User Location Access (`dcim_user_location_access`)](#user-location-access-dcim_user_location_access)
- [6. Audit](#6-audit)
  - [Audit Logs (`dcim_audit_log`)](#audit-logs-dcim_audit_log)

---

## 1. Dependency Hierarchy (Order of Insertion)

Due to **Foreign Key constraints**, data must be inserted in a specific order. Follow this hierarchy to avoid `ORA-02291` (Integrity Constraint Violation) errors.

### Core Infrastructure
1. **Location** (`dcim_location`) - *Top level*
2. **Building** (`dcim_building`) - *Depends on Location*
3. **Wing** (`dcim_wing`) - *Depends on Building + Location*
4. **Floor** (`dcim_floor`) - *Depends on Wing + Building + Location*
5. **Datacenter** (`dcim_datacenter`) - *Depends on Floor + Wing + Building + Location*

### Device Catalog
1. **Make** (`dcim_make`) - *Manufacturers (e.g., Dell)*
2. **Device Type** (`dcim_device_type`) - *Depends on Make (e.g., Server)*
3. **Model** (`dcim_model`) - *Depends on Device Type + Make (e.g., R740)*

### Assets
1. **Asset Owner** (`dcim_asset_owner`)
2. **Rack** (`dcim_rack`) - *Depends on Datacenter hierarchy*
3. **Device** (`dcim_device`) - *Depends on Rack + Model + Asset Owner*

---

## 2. Versioning

Check the current Alembic migration version.

```sql
SELECT * FROM alembic_version;
```

---

## 3. Core Infrastructure

### Locations (`dcim_location`)
Top-level hierarchy (e.g., "New York", "London").

```sql
-- INSERT
INSERT INTO dcim_location (name, description, build_image)
VALUES ('Headquarters', 'Main Campus', 'base64_string_here');

-- UPDATE
UPDATE dcim_location SET description = 'Updated Description' WHERE name = 'Headquarters';

-- DELETE
DELETE FROM dcim_location WHERE name = 'Headquarters';

-- SELECT
SELECT * FROM dcim_location;
```

### Buildings (`dcim_building`)
Buildings within a location.

```sql
-- INSERT
INSERT INTO dcim_building (name, status, location_id, description, address)
VALUES ('Building A', 'active', 1, 'Main Office', '123 Tech Blvd');

-- UPDATE
UPDATE dcim_building SET status = 'inactive' WHERE name = 'Building A';

-- DELETE
DELETE FROM dcim_building WHERE name = 'Building A';

-- SELECT
SELECT * FROM dcim_building WHERE location_id = 1;
```

### Wings (`dcim_wing`)
Wings or sections within a building.

```sql
-- INSERT
INSERT INTO dcim_wing (name, location_id, building_id, description)
VALUES ('West Wing', 1, 1, 'Engineering Dept');

-- UPDATE
UPDATE dcim_wing SET description = 'Renovated' WHERE name = 'West Wing';

-- DELETE
DELETE FROM dcim_wing WHERE id = 10;

-- SELECT
SELECT * FROM dcim_wing WHERE building_id = 1;
```

### Floors (`dcim_floor`)
Floors within a wing/building.

```sql
-- INSERT
INSERT INTO dcim_floor (name, location_id, building_id, wing_id, description)
VALUES ('1st Floor', 1, 1, 1, 'Server Rooms');

-- SELECT
SELECT * FROM dcim_floor WHERE building_id = 1;
```

### Datacenters (`dcim_datacenter`)
Specific datacenter rooms or halls.

```sql
-- INSERT
INSERT INTO dcim_datacenter (name, location_id, building_id, wing_id, floor_id, description)
VALUES ('DC Room 1', 1, 1, 1, 1, 'Primary DC');

-- SELECT
SELECT * FROM dcim_datacenter WHERE floor_id = 1;
```

---

## 4. Assets & Inventory

### Racks (`dcim_rack`)
Server racks.

```sql
-- INSERT
INSERT INTO dcim_rack (name, datacenter_id, floor_id, wing_id, building_id, location_id, height, space_available)
VALUES ('Rack-01', 1, 1, 1, 1, 1, 42, 42);

-- UPDATE (Update space usage)
UPDATE dcim_rack SET space_used = 10, space_available = 32 WHERE name = 'Rack-01';

-- SELECT
SELECT * FROM dcim_rack WHERE datacenter_id = 1;
```

### Devices (`dcim_device`)
Physical devices (Servers, Switches, etc.).

```sql
-- INSERT
INSERT INTO dcim_device (name, serial_no, rack_id, position, status, ip)
VALUES ('Server-01', 'SN123456', 1, 10, 'active', '192.168.1.10');

-- UPDATE
UPDATE dcim_device SET status = 'maintenance' WHERE name = 'Server-01';

-- SELECT
SELECT * FROM dcim_device WHERE rack_id = 1;
```

### Device Types (`dcim_device_type`)
Categories of devices.

```sql
-- INSERT
INSERT INTO dcim_device_type (name, make_id, description) VALUES ('Server', 1, 'Compute Node');

-- SELECT
SELECT * FROM dcim_device_type;
```

### Makes (`dcim_make`)
Manufacturers (e.g., Dell, HP).

```sql
-- INSERT
INSERT INTO dcim_make (name) VALUES ('Dell');

-- SELECT
SELECT * FROM dcim_make;
```

### Models (`dcim_model`)
Specific models (e.g., PowerEdge R740).

```sql
-- INSERT
INSERT INTO dcim_model (name, make_id, device_type_id, height) 
VALUES ('PowerEdge R740', 1, 1, 2);

-- SELECT
SELECT * FROM dcim_model;
```

### Asset Owners (`dcim_asset_owner`)
Owners of assets (Departments/Teams).

```sql
-- INSERT
INSERT INTO dcim_asset_owner (name, location_id, description) 
VALUES ('IT Ops', 1, 'Infrastructure Team');

-- SELECT
SELECT * FROM dcim_asset_owner;
```

### Applications Mapped (`dcim_applications_mapped`)
Applications running on assets.

```sql
-- INSERT
INSERT INTO dcim_applications_mapped (name, asset_owner_id, description)
VALUES ('ERP System', 1, 'Enterprise Resource Planning');

-- SELECT
SELECT * FROM dcim_applications_mapped;
```

### Environments (`dcim_environment`)
e.g., Production, Staging.

```sql
-- INSERT
INSERT INTO dcim_environment (name, env_code, description)
VALUES ('Production', 'PROD', 'Live Environment');

-- SELECT
SELECT * FROM dcim_environment;
```

---

## 5. Authentication & RBAC

### Users (`dcim_user`)

```sql
-- INSERT
INSERT INTO dcim_user (name, email, full_name, is_active)
VALUES ('admin', 'admin@example.com', 'System Admin', 1);

-- UPDATE
UPDATE dcim_user SET is_active = 0 WHERE name = 'jdoe';

-- SELECT
SELECT * FROM dcim_user;
```

### Tokens (`dcim_user_token`)
API Tokens.

```sql
-- SELECT
SELECT * FROM dcim_user_token WHERE user_id = 1;
```

### Roles (`dcim_rbac_role`)

```sql
-- INSERT
INSERT INTO dcim_rbac_role (name, code, is_active, description)
VALUES ('Administrator', 'ADMIN', 1, 'Full Access');

-- SELECT
SELECT * FROM dcim_rbac_role;
```

### User Roles (`dcim_rbac_user_role`)
Mapping users to roles.

```sql
-- INSERT
INSERT INTO dcim_rbac_user_role (user_id, role_id) VALUES (1, 1);

-- SELECT
SELECT * FROM dcim_rbac_user_role;
```

### Menus & Sub Menus (`dcim_menu`, `dcim_sub_menu`)
Navigation headers and items.

```sql
-- INSERT
INSERT INTO dcim_menu (header_name, code, sort_order) VALUES ('Dashboard', 'DASHBOARD', 1);

INSERT INTO dcim_sub_menu (display_name, page_url, code, menu_id) 
VALUES ('Overview', '/dashboard', 'DASH_OVERVIEW', 1);

-- SELECT
SELECT * FROM dcim_menu;
SELECT * FROM dcim_sub_menu;
```

### Role Access (`dcim_rbac_role_sub_menu_access`)
Permission for roles to view menus.

```sql
-- INSERT
INSERT INTO dcim_rbac_role_sub_menu_access (role_id, sub_menu_id, can_view)
VALUES (1, 1, 1);

-- SELECT
SELECT * FROM dcim_rbac_role_sub_menu_access;
```

### User Location Access (`dcim_user_location_access`)
Scoping users to specific locations.

```sql
-- INSERT
INSERT INTO dcim_user_location_access (user_id, location_id) VALUES (1, 1);

-- SELECT
SELECT * FROM dcim_user_location_access;
```

---

## 6. Audit

### Audit Logs (`dcim_audit_log`)
Tracks all changes.

```sql
-- SELECT RECENT LOGS
SELECT * FROM dcim_audit_log ORDER BY time DESC FETCH FIRST 50 ROWS ONLY;

-- INSERT (Usually handled automatically by app)
INSERT INTO dcim_audit_log (user_id, action, type, object_id, message)
VALUES (1, 'update', 'device', 101, 'Changed status to maintenance');
```
