# DCIM Database Schema Documentation

## Overview

This document provides comprehensive documentation for the DCIM (Data Center Infrastructure Management) database schema.

**Database Information:**
- Database Type: Oracle Database  
- Schema Name: `dcim`
- Total Tables: 23
- Migration System: Alembic
- Current Migration: `001_complete_schema`

## Quick Reference

### Table Categories
1. **User & Authentication** (2 tables): `dcim_user`, `dcim_user_token`
2. **RBAC** (3 tables): `dcim_rbac_role`, `dcim_rbac_user_role`, `dcim_user_location_access`
3. **Menu & Permissions** (3 tables): `dcim_menu`, `dcim_sub_menu`, `dcim_rbac_role_sub_menu_access`
4. **Infrastructure** (5 tables): `dcim_location`, `dcim_building`, `dcim_wing`, `dcim_floor`, `dcim_datacenter`
5. **Device Catalog** (3 tables): `dcim_make`, `dcim_device_type`, `dcim_model`
6. **Asset Management** (4 tables): `dcim_rack`, `dcim_device`, `dcim_asset_owner`, `dcim_applications_mapped`
7. **Metadata** (1 table): `dcim_environment`
8. **System** (2 tables): `alembic_version`, `dcim_audit_log`

---

## Oracle Sequences and Triggers

### Auto-Increment Implementation

Oracle doesn't support `AUTO_INCREMENT`. We use **sequences** and **triggers**.

**Naming Convention:**
- Sequence: `{table_name}_seq` (e.g., `dcim_user_seq`)
- Trigger: `{table_name}_trg` (e.g., `dcim_user_trg`)
- Starting Value: 100 (seed data uses IDs 1-99)

**Trigger Template:**
```sql
CREATE OR REPLACE TRIGGER {table_name}_trg
BEFORE INSERT ON {table_name}
FOR EACH ROW
BEGIN
    IF :NEW.id IS NULL THEN
        SELECT {table_name}_seq.NEXTVAL INTO :NEW.id FROM DUAL;
    END IF;
END;
```

### Tables with Sequences and Triggers (21 total)

| # | Table | Sequence | Trigger |
|---|-------|----------|---------|
| 1 | dcim_user | dcim_user_seq | dcim_user_trg |
| 2 | dcim_user_token | dcim_user_token_seq | dcim_user_token_trg |
| 3 | dcim_location | dcim_location_seq | dcim_location_trg |
| 4 | dcim_building | dcim_building_seq | dcim_building_trg |
| 5 | dcim_wing | dcim_wing_seq | dcim_wing_trg |
| 6 | dcim_floor | dcim_floor_seq | dcim_floor_trg |
| 7 | dcim_datacenter | dcim_datacenter_seq | dcim_datacenter_trg |
| 8 | dcim_make | dcim_make_seq | dcim_make_trg |
| 9 | dcim_device_type | dcim_device_type_seq | dcim_device_type_trg |
| 10 | dcim_model | dcim_model_seq | dcim_model_trg |
| 11 | dcim_asset_owner | dcim_asset_owner_seq | dcim_asset_owner_trg |
| 12 | dcim_applications_mapped | dcim_applications_mapped_seq | dcim_applications_mapped_trg |
| 13 | dcim_environment | dcim_environment_seq | dcim_environment_trg |
| 14 | dcim_rack | dcim_rack_seq | dcim_rack_trg |
| 15 | dcim_device | dcim_device_seq | dcim_device_trg |
| 16 | dcim_rbac_role | dcim_rbac_role_seq | dcim_rbac_role_trg |
| 17 | dcim_rbac_user_role | dcim_rbac_user_role_seq | dcim_rbac_user_role_trg |
| 18 | dcim_user_location_access | dcim_user_location_access_seq | dcim_user_location_access_trg |
| 19 | dcim_menu | dcim_menu_seq | dcim_menu_trg |
| 20 | dcim_sub_menu | dcim_sub_menu_seq | dcim_sub_menu_trg |
| 21 | dcim_audit_log | dcim_audit_log_seq | dcim_audit_log_trg |

**Note:** `dcim_rbac_role_sub_menu_access` uses composite PK `(role_id, sub_menu_id)` - no sequence/trigger needed.

---

## Index Summary

**Total Indexes:** 60 (16 unique + 44 non-unique)

### Unique Indexes (from UNIQUE constraints)
- `dcim_user`: name, email
- `dcim_user_token`: token_key
- `dcim_location`: name
- `dcim_building`: name
- `dcim_make`: name
- `dcim_device_type`: name
- `dcim_model`: name
- `dcim_asset_owner`: name
- `dcim_rack`: name
- `dcim_device`: name
- `dcim_rbac_role`: code
- `dcim_environment`: env_code
- `dcim_menu`: code
- `dcim_sub_menu`: code
- `dcim_user_location_access`: (user_id, location_id) composite

### Non-Unique Indexes (for foreign keys)
All foreign key columns are indexed for optimal JOIN performance:
- User tokens: user_id
- Infrastructure: location_id, building_id, wing_id, floor_id, datacenter_id
- Devices: all FK columns (rack_id, make_id, model_id, devicetype_id, etc.)
- RBAC: user_id, role_id, sub_menu_id
- Menus: menu_id, sort_order
- Audit Log: type, user_id

---

## Key Tables Reference

### dcim_user
**Purpose:** System users

**Key Columns:**
- `id` (PK, auto-increment)
- `name` (unique username)
- `email` (unique)
- `is_active` (1=active, 0=inactive)

**Relationships:**
- → dcim_user_token (one-to-many)
- → dcim_rbac_user_role (one-to-many)
- → dcim_user_location_access (one-to-many)

---

### dcim_device
**Purpose:** Physical devices in racks

**Key Columns:**
- `id` (PK, auto-increment)
- `name` (unique device name)
- `serial_no`, `position`, `status`
- `face_front`, `face_rear` (mounting orientation)
- `asset_user` (owner team)
- `space_required` (rack units)

**Relationships:**
- → dcim_rack (many-to-one)
- → dcim_make (many-to-one)
- → dcim_model (many-to-one)
- → dcim_device_type (many-to-one)
- → dcim_location, dcim_building, etc. (many-to-one)

**10 Foreign Keys:** rack_id, make_id, model_id, devicetype_id, location_id, building_id, wings_id, floor_id, dc_id, applications_mapped_id

---

### dcim_rack
**Purpose:** Server racks in datacenters

**Key Columns:**
- `id` (PK, auto-increment)
- `name` (unique rack name)
- `height` (total U)
- `space_used`, `space_available` (capacity tracking)
- `status` (active, maintenance, etc.)

**Relationships:**
- → dcim_datacenter (many-to-one)
- → dcim_location, dcim_building, dcim_wing, dcim_floor (many-to-one)
- ← dcim_device (one-to-many)

---

### dcim_audit_log
**Purpose:** Track system changes

**Key Columns:**
- `id` (PK, auto-increment)
- `time` (timestamp)
- `action` (create/update/delete)
- `type` (entity type)
- `user_id` (who made the change)

---

## Database Maintenance Commands

### Check Sequences
```sql
SELECT sequence_name, last_number 
FROM all_sequences 
WHERE sequence_owner = 'DCIM' 
ORDER BY sequence_name;
```

### Check Triggers
```sql
SELECT trigger_name, status 
FROM all_triggers 
WHERE owner = 'DCIM' 
ORDER BY trigger_name;
```

### Check Indexes
```sql
SELECT index_name, table_name, uniqueness 
FROM all_indexes 
WHERE owner = 'DCIM' 
ORDER BY table_name, index_name;
```

### Check Foreign Keys
```sql
SELECT constraint_name, table_name, delete_rule
FROM all_constraints 
WHERE owner = 'DCIM' AND constraint_type = 'R'
ORDER BY table_name;
```

---

## Migration Commands

```bash
# Run migration
make migrate-up

# Seed database
make seed

# Check current version
cd dcim_alembic_db_migration && alembic current

# View history
cd dcim_alembic_db_migration && alembic history

# Downgrade (drop all)
cd dcim_alembic_db_migration && alembic downgrade base
```

---

## Performance Notes

- **All foreign keys are indexed** for optimal JOIN performance
- **Infrastructure hierarchy** uses CASCADE deletes
- **Device references** use SET NULL to preserve data
- **Sequences** use default caching (20 values)

---

## Version History

| Version | Date | Description |
|---------|------|-------------|
| 1.0 | 2025-12-16 | Initial schema with 23 tables, 21 sequences/triggers, 60 indexes |

---

For detailed table schemas, see migration file: `alembic/versions/001_complete_schema.py`
