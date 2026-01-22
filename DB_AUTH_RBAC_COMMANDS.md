# DCIM Authentication & RBAC Database Commands

This document provides a reference for **raw SQL commands** specifically for **Authentication and Role-Based Access Control (RBAC)** tables in the DCIM database.

> **⚠️ IMPORTANT**:
> - These commands are based on the latest **FastAPI Models** (`dcim_backend_fastapi/app/models/auth_models.py`).
> - The database schema should be managed via **Alembic Migrations**.
> - SQL syntax below is for **Oracle SQL**.

---

## 📋 Table of Contents

- [1. Users (`dcim_user`)](#1-users-dcim_user)
- [2. Tokens (`dcim_user_token`)](#2-tokens-dcim_user_token)
- [3. Roles (`dcim_rbac_role`)](#3-roles-dcim_rbac_role)
- [4. User Roles (`dcim_rbac_user_role`)](#4-user-roles-dcim_rbac_user_role)
- [5. Menus (`dcim_menu`)](#5-menus-dcim_menu)
- [6. Sub Menus (`dcim_sub_menu`)](#6-sub-menus-dcim_sub_menu)
- [7. Role Access (`dcim_rbac_role_sub_menu_access`)](#7-role-access-dcim_rbac_role_sub_menu_access)
- [8. User Location Access (`dcim_user_location_access`)](#8-user-location-access-dcim_user_location_access)

---

## 1. Users (`dcim_user`)

```sql
-- INSERT
INSERT INTO dcim_user (name, email, full_name, is_active)
VALUES ('admin', 'admin@example.com', 'System Admin', 1);

-- UPDATE
UPDATE dcim_user SET is_active = 0 WHERE name = 'jdoe';

-- SELECT
SELECT * FROM dcim_user;

-- DELETE (Hard Delete)
DELETE FROM dcim_user WHERE name = 'jdoe';
```

## 2. Tokens (`dcim_user_token`)
API Tokens.

```sql
-- SELECT
SELECT * FROM dcim_user_token WHERE user_id = 1;
```

## 3. Roles (`dcim_rbac_role`)

```sql
-- INSERT
INSERT INTO dcim_rbac_role (name, code, is_active, description)
VALUES ('Administrator', 'ADMIN', 1, 'Full Access');

-- SELECT
-- SELECT
SELECT * FROM dcim_rbac_role;

-- SELECT (Names and Codes only)
SELECT name, code FROM dcim_rbac_role;
```

## 4. User Roles (`dcim_rbac_user_role`)
Mapping users to roles.

```sql
-- INSERT
INSERT INTO dcim_rbac_user_role (user_id, role_id) VALUES (1, 1);

-- SELECT
-- SELECT
SELECT * FROM dcim_rbac_user_role;

-- SELECT (Join with User and Role details)
SELECT 
    u.id, 
    u.name AS username, 
    u.full_name, 
    r.name AS role_name, 
    r.code AS role_code
FROM dcim_user u
JOIN dcim_rbac_user_role ur ON u.id = ur.user_id
JOIN dcim_rbac_role r ON ur.role_id = r.id;

-- INSERT (Map User to Role using Subqueries)
INSERT INTO dcim_rbac_user_role (user_id, role_id) 
VALUES (
    (SELECT id FROM dcim_user WHERE name = 'jdoe'), 
    (SELECT id FROM dcim_rbac_role WHERE code = 'ADMIN')
);

-- UPDATE (Change User Role)
UPDATE dcim_rbac_user_role 
SET role_id = (SELECT id FROM dcim_rbac_role WHERE code = 'NEW_ROLE_CODE')
WHERE user_id = (SELECT id FROM dcim_user WHERE name = 'jdoe');

-- DELETE (Remove Role Mapping)
DELETE FROM dcim_rbac_user_role 
WHERE user_id = (SELECT id FROM dcim_user WHERE name = 'jdoe');
```

## 5. Menus (`dcim_menu`)
Navigation headers.

```sql
-- INSERT
INSERT INTO dcim_menu (header_name, code, sort_order) VALUES ('Dashboard', 'DASHBOARD', 1);

-- SELECT
SELECT * FROM dcim_menu;
```

## 6. Sub Menus (`dcim_sub_menu`)
Specific page links.

```sql
-- INSERT
INSERT INTO dcim_sub_menu (display_name, page_url, code, menu_id) 
VALUES ('Overview', '/dashboard', 'DASH_OVERVIEW', 1);

-- SELECT
SELECT * FROM dcim_sub_menu;
```

## 7. Role Access (`dcim_rbac_role_sub_menu_access`)
Permission for roles to view menus.

```sql
-- INSERT
INSERT INTO dcim_rbac_role_sub_menu_access (role_id, sub_menu_id, can_view)
VALUES (1, 1, 1);

-- SELECT
SELECT * FROM dcim_rbac_role_sub_menu_access;
```

## 8. User Location Access (`dcim_user_location_access`)
Scoping users to specific locations.

```sql
-- INSERT
INSERT INTO dcim_user_location_access (user_id, location_id) VALUES (1, 1);

-- SELECT
SELECT * FROM dcim_user_location_access;
```
