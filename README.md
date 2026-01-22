# DCIM Repository

**Data Center Infrastructure Management (DCIM) System**

This project is a comprehensive DCIM solution featuring a high-performance **FastAPI** backend and a modern **Angular** frontend. It is designed to manage data center assets, location hierarchies, and audit logs with enterprise-grade features like RBAC (Role-Based Access Control) and Oracle Database integration.

## Table of Contents

- [Introduction](#introduction)
- [Project Architecture](#project-architecture)
- [Prerequisites](#prerequisites)
- [Quick Start (Online)](#quick-start-online)
- [Air-Gapped / Offline Setup](#air-gapped--offline-setup)
- [Using Internal Repositories (Nexus/JFrog)](#using-internal-repositories-nexusjfrog)
- [Service Management & Running](#service-management--running)
  - [Using Makefile](#using-makefile)
  - [Manual Backend Startup](#manual-backend-startup)
  - [Nginx (Local Proxy)](#nginx-local-proxy)
- [Nginx Configuration & Deployment](#nginx-configuration--deployment)
- [Database Guide](#database-guide)
  - [Oracle Setup](#oracle-setup)
  - [Using External / Remote Oracle Database](#using-external--remote-oracle-database)
  - [Schema Modelling & Migrations](#schema-modelling--migrations)
  - [Data Seeding](#data-seeding)
  - [Manual Seed & Migration Workflows](#manual-seed--migration-workflows)
- [Backend Development](#backend-development)
  - [Structure](#backend-structure)
  - [Authentication & Tokens](#authentication--tokens)
  - [Logging System (Deep Dive)](#logging-system-deep-dive)
- [Frontend Development](#frontend-development)
- [Environment Variables](#environment-variables)
- [Makefile Commands](#makefile-commands)
- [API Documentation](#api-documentation)
- [Troubleshooting](#troubleshooting)

---

## Introduction

The DCIM system provides a unified interface for tracking data center operations. Core features include:
- **Location Hierarchy**: Data Center -> Building -> Floor -> Wing -> Room -> Rack.
- **Asset Management**: Track devices, servers, and network equipment within racks.
- **RBAC**: Granular permission system with Users, Roles, and Menu access control.
- **Auditing**: Comprehensive audit logging for all changes.

## Project Architecture

The repository is organized as a monorepo:

```
dcim-repo/
├── dcim_backend_fastapi/     # Backend Service (FastAPI)
│   ├── app/
│   │   ├── api/              # API Route Handlers
│   │   ├── core/             # Config, Logging, Security
│   │   ├── db/               # Database Session Manager
│   │   ├── models/           # SQLAlchemy Database Models
│   │   └── schemas/          # Pydantic Schemas (Request/Response)
│   └── tests/                # Pytest Suite
├── dcim_frontend/            # Frontend Application (Angular 19+)
│   ├── src/app/              # Components, Services, Guards
│   └── src/assets/           # Images, Icons
├── dcim_alembic_db_migration/# Database Migrations (Alembic)
│   ├── alembic/              # Migration versions (python scripts)
│   └── db_scripts/           # Raw SQL Seed scripts
└── Makefile                  # Central command runner
```

---

## Prerequisites

- **Python**: 3.10+
- **Node.js**: 18+ (LTS)
- **Docker & Docker Compose**: For running the local Oracle Database.
- **Make**: For running project commands.

---

## Quick Start (Online)

If you have internet access, follow these steps to get running immediately.

### 1. Start Oracle Database
We use Oracle XE in a Docker container.
```bash
make oracle-setup
# Wait for "DATABASE IS READY TO USE!" in the logs...
```

### 2. Install Dependencies
```bash
make install-backend
make install-frontend
```

### 3. Create Schema & Migrate
This creates the `dcim` user and applies all database tables.
```bash
make create-schema
```

### 4. Seed Data
Populate the DB with initial users, roles, and sample locations.
```bash
make seed-data
```

### 5. Start Services
Start both Backend (Port 8000) and Frontend (Port 4200).
```bash
make run-all
```

- **Frontend**: http://localhost:4200
- **Swagger UI**: http://localhost:8000/docs
- **Login**: `admin` / `admin` (or check `seed_dcim.sql`)

---

## Air-Gapped / Offline Setup

For isolated environments (e.g., secure labs/VMs) without internet access.

### Step 1: Preparation (On Internet-Connected Machine)

You need to download all dependencies and transfer them to the target machine.

**1. Clone Repo**
```bash
git clone https://github.com/organization/dcim-repo.git
cd dcim-repo
```

**2. Download Python Packages**
```bash
mkdir backend_packages
# Download wheels for all requirements
pip download -r dcim_backend_fastapi/app/requirements.txt -d backend_packages
```

**3. Download NPM Cache**
The most reliable way is to populate a local npm cache.
```bash
cd dcim_frontend
# Install to generate a lockfile (if not present) and populate default cache
npm install
# Create a local cache directory
mkdir ../frontend_cache
# Cache all dependencies into the local folder
npm cache add . --cache ../frontend_cache
cd ..
```

**4. Save Docker Image**
```bash
docker pull gvenzl/oracle-xe
docker save gvenzl/oracle-xe -o oracle-xe.tar
```

**5. Transfer Files**
Copy `dcim-repo` (with `backend_packages`, `frontend_cache`, `oracle-xe.tar`) to the air-gapped machine.

### Step 2: Installation (On Air-Gapped Machine)

**1. Load Docker Image**
```bash
docker load -i oracle-xe.tar
```

**2. Install Backend (Offline)**
```bash
cd dcim_backend_fastapi
# Install using local wheels
pip install --no-index --find-links=../backend_packages -r app/requirements.txt
```

**3. Install Frontend (Offline)**
```bash
cd dcim_frontend
# Configure npm to use the local cache
npm config set cache ../frontend_cache
npm install --offline
```

**4. Proceed with Standard Setup**
Now run the standard commands:
```bash
make oracle-setup
make create-schema
make seed-data
make run-all
```

---

## Using Internal Repositories (Nexus/JFrog)

If your organization uses an internal artifact repository (like Sonatype Nexus or JFrog Artifactory) to proxy PyPI and NPM, configure your environment as follows.

### Python (pip)

**Option 1: Environment Variable (Recommended)**
```bash
# Set the index URL to your internal repo (example for Nexus)
export PIP_INDEX_URL=https://nexus.example.com/repository/pypi-group/simple

# Then install as normal
make install-backend
```

**Option 2: pip.conf**
Create or edit `~/.pip/pip.conf` (Linux/macOS) or `%APPDATA%\pip\pip.ini` (Windows):
```ini
[global]
index-url = https://nexus.example.com/repository/pypi-group/simple
trusted-host = nexus.example.com
```

**Authentication:**
If your repo requires authentication, embed credentials in the URL:
`https://username:password@nexus.example.com/...`
Or use a `.netrc` file (safer):
```
machine nexus.example.com
login your_username
password your_password
```

### Node.js (npm)

**Option 1: Project-level .npmrc**
Create a `.npmrc` file in the `dcim_frontend` directory:
```ini
registry=https://nexus.example.com/repository/npm-group/
```

**Option 2: Global Configuration**
```bash
npm config set registry https://nexus.example.com/repository/npm-group/
```

**Authentication:**
If auth is required, you usually need an auth token (e.g., `_auth` or `_authToken`) in your `.npmrc`.
```ini
registry=https://nexus.example.com/repository/npm-group/
//nexus.example.com/repository/npm-group/:_authToken=NpmToken.YOUR-TOKEN-HERE
```

---

## Service Management & Running

### Using Makefile
Top-level commands for managing the lifecycle of the application:
```bash
make run-all       # Start both Backend & Frontend
make backend       # Start Backend only (http://localhost:8000)
make frontend      # Start Frontend only (http://localhost:4200)
make stop-backend  # Stop backend process
make stop-frontend # Stop frontend process
```

### Manual Backend Startup
If you need to run the backend manually (e.g., for specific debugging):
```bash
# Verify port availability
lsof -i :8000
pkill -9 -f uvicorn

# Install dependencies and run
cd dcim_backend_fastapi
pip install -r app/requirements.txt
uvicorn app.main:app --reload
```

### Nginx (Local Proxy)
Run nginx as a reverse proxy for specific local development scenarios (mimicking production routing):

**Prerequisites:**
1. Install nginx: `make nginx-install`
2. Build frontend: `cd dcim_frontend && npm run build`
3. Ensure backend is running: `make backend`

**Start Nginx:**
```bash
make nginx-local
```
- Runs on port **8080**
- Serves static frontend files
- Proxies `/api` to `localhost:8000`
- Access: **http://localhost:8080**

---

## Nginx Configuration & Deployment

The project includes a comprehensive Nginx setup in the `nginx/` directory, capable of handling local development, production deployment, SSL termination, and static asset serving.

### 1. Environments

**Local Development (`make nginx-local`)**
- **Config**: Uses `nginx-local.conf` (HTTP only).
- **Port**: 8080 (to avoid sudo/system conflicts).
- **Routing**: PROXIES `/api` to `localhost:8000`, SERVES frontend from `dcim_frontend/dist`.

**Production / Docker**
- **Config**: Uses `nginx.conf` (HTTP + HTTPS).
- **Port**: 80 (Redirects to 443) and 443.
- **SSL**: Enabled by default (requires certificates).
- **Routing**: Upstream blocks define backend targets.

### 2. Enabling SSL/HTTPS (Production)

1. **Place Certificates**:
   Put your `cert.pem` and `key.pem` in `nginx/ssl/` (or designated volume mount).

2. **Update Configuration**:
   In `nginx/conf.d/ssl.conf`:
   ```nginx
   ssl_certificate /etc/nginx/ssl/cert.pem;
   ssl_certificate_key /etc/nginx/ssl/key.pem;
   ```

3. **Docker Volume**:
   Ensure the certificates are mounted into the container at runtime:
   ```yaml
   volumes:
     - ./certs:/etc/nginx/ssl:ro
   ```

### 3. Serving Static Device Images & On-the-Fly Image Resizing

The `nginx/conf.d/images.conf` file configures Nginx to serve static device images and perform on-the-fly resizing using the `http_image_filter_module`.

**Nginx Image Routing Logic:**

1.  **Standard Images** (`/images/filename.jpg`):
    -   Nginx looks for the file in `/app/static/device_images/`.
    -   If found, it serves it directly with caching headers.
    -   If not found locally, it proxies to the backend (Dev mode fallback).

2.  **Resized Images** (`/images/100/100/filename.jpg`):
    -   Pattern: `/images/<width>/<height>/<filename>`.
    -   Nginx handles the request, but currently relies on the backend or local file presence.
    -   The module can resize `try_files` matches.

3.  **Frontend URL Construction**:
    -   **Zero-Config on Frontend**: The frontend contains **no hardcoded image URLs**.
    -   The Backend API sends the complete `image_base_url` prefix based on its environment configuration (`app/core/config.py`).
    -   **Dev/UAT**: Backend automatically sets `image_base_url` to `http://127.0.0.1:8000/images/` (absolute) so split Front/Back works immediately.
    -   **Prod**: Backend defaults `image_base_url` to `/images/` (relative) so requests use the browser's origin (e.g., `https://dcim.company.com/images/...`).
    -   **Custom**: You can override this behavior by setting the `DEVICE_IMAGE_BASE_URL` environment variable in the Backend.
    -   Frontend Logic: `Final URL = API Response (image_base_url) + API Response (filename)`.

## Nginx Deployment Configuration (dcim.conf)

For production deployments, you might want to consolidate routing into a single configuration file (often named `dcim.conf` or `default.conf`).

The current repository uses a split structure in `nginx/conf.d/`:
-   **`frontend.conf`**: Serves the Angular application.
-   **`backend.conf`**: Proxies `/api/` requests to the FastAPI backend.
-   **`images.conf`**: Handles image serving and on-the-fly resizing.

### Unified `dcim.conf` Example

A unified configuration file would look like this:

```nginx
# Upstream definition for Backend
upstream backend_api {
    server dcim-backend:8000;
}

server {
    listen 80;
    server_name localhost;

    # 1. Frontend: Serve Angular App
    location / {
        root /usr/share/nginx/html;
        try_files $uri $uri/ /index.html;
        
        # Cache Static Assets
        location ~* \.(js|css|png|jpg|jpeg|gif|ico|svg)$ {
            expires 1y;
            add_header Cache-Control "public, immutable";
        }
    }

    # 2. Backend: Proxy API Requests
    location /api/ {
        proxy_pass http://backend_api;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }

    # 3. Backend: Documentation
    location /docs { proxy_pass http://backend_api/docs; }
    location /redoc { proxy_pass http://backend_api/redoc; }
    location /openapi.json { proxy_pass http://backend_api/openapi.json; }

    # 4. Images: Standard Serving & Resizing
    
    # Resize: /images/100/100/img.jpg
    location ~* ^/images/(\d+)/(\d+)/(.+\.(jpg|jpeg|png|gif|webp))$ {
        set $width $1;
        set $height $2;
        set $image_file $3;
        root /app/static/device_images;
        try_files /$image_file @proxy_resize; 
    }

    # Standard: /images/img.jpg
    location ~* ^/images/([^/]+\.(jpg|jpeg|png|gif|webp))$ {
        root /app/static/device_images;
        try_files /$1 @proxy_original;
    }

    # Fallback to backend for resizing/serving if file missing
    location @proxy_resize {
        proxy_pass http://backend_api/static/device_images/$image_file?width=$width&height=$height;
    }
    location @proxy_original {
        proxy_pass http://backend_api/static/device_images/$image_file;
    }
}
```

### Containerized Backend Configuration

When deploying the Backend as a container (e.g., Docker), Nginx acts as the reverse proxy. Here are the critical configuration elements:

1.  **Upstream Definition (`nginx/conf.d/upstreams.conf`)**:
    Use the **service name** defined in your `docker-compose.yml` (e.g., `backend` or `dcim-backend`). Nginx will resolve this hostname to the container's IP using Docker's internal DNS.

    ```nginx
    upstream backend_api {
        server backend:8000; # 'backend' must match container name
        keepalive 32;        # Reuse connections for performance
    }
    ```

2.  **Proxy Headers (`nginx/conf.d/backend.conf`)**:
    FastAPI needs to know it's running behind a proxy to generate correct URLs (e.g., in `next_page` links or `image_base_url`). You **must** forward these headers:

    ```nginx
    location /api/ {
        proxy_pass http://backend_api;
        
        # Crucial for FastAPI to know the real Client IP and Scheme (http vs https)
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
    ```

3.  **Networking**:
    Ensure both the Nginx container and Backend container are on the **same Docker network**.
    -   Example: `docker network create dcim-net` and assign both services to it.

### Development Nginx Configuration

For local development where SSL is not required, use this simplified configuration. It enables CORS and basic logging for easier debugging.

```nginx
server {
    listen 80;
    server_name localhost;

    # Access Logs for Debugging
    access_log /var/log/nginx/access.log combined;
    error_log /var/log/nginx/error.log debug;

    # 1. Frontend Proxy (Angular Dev Server)
    # Use this if you are running `ng serve` separately
    # location / {
    #     proxy_pass http://frontend:4200;
    #     proxy_http_version 1.1;
    #     proxy_set_header Upgrade $http_upgrade;
    #     proxy_set_header Connection "upgrade";
    # }

    # 1. Frontend Static (Standard Build)
    location / {
        root /usr/share/nginx/html;
        try_files $uri $uri/ /index.html;
    }

    # 2. Backend API
    location /api/ {
        proxy_pass http://backend_api;
        proxy_set_header Host $host;
        # CORS for Local Dev
        add_header 'Access-Control-Allow-Origin' '*';
    }

    # 3. Images (No resize/cache complexity for dev)
    location /images/ {
        root /app/static/device_images;
        try_files $uri @proxy_original;
    }
    
    location @proxy_original {
        proxy_pass http://backend_api/static/device_images/$uri;
    }
}
```

### Production Nginx Configuration (with SSL)

For production, you **must** use SSL/TLS. This configuration forces HTTPS, enables HTTP/2, and secures cookies.

**Prerequisites:**
-   Certificate file: `/etc/nginx/ssl/fullchain.pem`
-   Key file: `/etc/nginx/ssl/privkey.pem`

```nginx
# 1. HTTP -> HTTPS Redirect
server {
    listen 80;
    server_name dcim.yourdomain.com;
    return 301 https://$host$request_uri;
}

# 2. Main HTTPS Server
server {
    listen 443 ssl http2;
    server_name dcim.yourdomain.com;

    # SSL Certs
    ssl_certificate /etc/nginx/ssl/fullchain.pem;
    ssl_certificate_key /etc/nginx/ssl/privkey.pem;
    
    # Modern SSL Config (Recommended by Mozilla)
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256:ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384;
    ssl_prefer_server_ciphers on;
    ssl_session_cache shared:SSL:10m;
    
    # Security Headers
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header X-Frame-Options "SAMEORIGIN";
    add_header X-Content-Type-Options "nosniff";

    # ... Include same Location blocks as Unified Config ...
    
    location / {
        root /usr/share/nginx/html;
        try_files $uri $uri/ /index.html;
    }

    location /api/ {
        proxy_pass http://backend_api;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto https; # Important: Tell Backend it's HTTPS
    }

    # Images (Standard + Resize)
    location ~* ^/images/(\d+)/(\d+)/(.+)$ {
        # ... Resize logic ...
    }
    location /images/ {
        root /app/static/device_images;
    }
}
```

**URL Patterns:**
- **Original**: `GET /images/my-device.jpg`
- **Resized**: `GET /images/200/200/my-device.jpg` (Returns 200x200 version)
- **Logic**:
  1.  Checks for resized image in Nginx cache (`/tmp/nginx_image_cache`).
  2.  If missing, fetches original from disk or backend.
  3.  Resizes image using `image_filter`.
  4.  Stores result in cache for 1 hour.

**B. Docker Image Recommendation (Red Hat)**
To use this feature, Nginx **must** have the `http_image_filter_module` loaded.

For a **Red Hat** based environment, we recommend building a custom image based on the official UBI (Universal Base Image) to ensure the module is present and compatible.

**Recommended Dockerfile (`nginx/Dockerfile`):**
```dockerfile
# Base on official Red Hat UBI 9 Nginx image
FROM registry.access.redhat.com/ubi9/nginx-122

# Switch to root to install packages
USER 0

# Install the image filter module
RUN dnf install -y nginx-mod-http-image-filter && \
    dnf clean all

# Enable the module in main config (if not auto-loaded)
# Usually UBI nginx loads modules from /etc/nginx/modules/*.conf automatically
# But ensure this line exists in nginx.conf main context if needed:
# load_module modules/ngx_http_image_filter_module.so;

# Switch back to default unprivileged user
USER 1001

# Copy project configurations
COPY nginx.conf /etc/nginx/nginx.conf
COPY conf.d/ /etc/nginx/conf.d/
```

**C. Air-Gapped / Offline Module Installation**

If your build environment has NO internet access, `dnf install` will fail. You must download the RPMs on a connected machine first.

**1. On Connected Machine:**
Download the `nginx-mod-http-image-filter` and its dependencies (like `gd`) for RHEL/UBI 9.
```bash
# Create a directory for RPMs
mkdir nginx_rpms
cd nginx_rpms

# Download packages (requires a RHEL/CentOS 9/Fedora system with dnf-utils)
dnf download --resolve nginx-mod-http-image-filter

# You should get files like:
# - nginx-mod-http-image-filter-1.22...rpm
# - gd-2.3...rpm
```

**2. Transfer:**
Copy the `nginx_rpms` folder to your air-gapped machine inside the `nginx/` directory.

**3. Update Dockerfile:**
Modify `nginx/Dockerfile` to install from local files:

```dockerfile
FROM registry.access.redhat.com/ubi9/nginx-122

USER 0

# Copy offline RPMs
COPY nginx_rpms/ /tmp/nginx_rpms/

# Install from local directory
RUN dnf install -y /tmp/nginx_rpms/*.rpm && \
    dnf clean all && \
    rm -rf /tmp/nginx_rpms

USER 1001

COPY nginx.conf /etc/nginx/nginx.conf
COPY conf.d/ /etc/nginx/conf.d/
```

**D. Setup Instructions (Docker Compose)**

**1. Docker Compose (Shared Volume)**
To allow Nginx to serve images directly, share the storage volume between Backend and Nginx containers:

```yaml
services:
  backend:
    volumes:
      - device_images_data:/app/static/device_images  # Backend writes here

  nginx:
    build: 
      context: ./nginx
      dockerfile: Dockerfile
    volumes:
      - device_images_data:/app/static/device_images:ro  # Nginx reads here
      - ./certs:/etc/nginx/ssl:ro  # Mount SSL certs
    depends_on:
      - backend

volumes:
  device_images_data:
```

**E. Podman (Air-Gapped / No Compose)**

If you are using **Podman** without `podman-compose`, use manual volume and network management.

**1. Create Network & Volume**

Creating a dedicated network allows your containers to communicate securely using their names (Service Discovery).

- **Why create a network?** It creates a private internal network. Containers attached to it can reach each other by using their container name as a hostname (e.g., Nginx can talk to `http://backend:8000`).
- **Why is it helpful?** It avoids exposing internal ports to the host and simplifies configuration (no need to hardcode IP addresses).

```bash
# Create a shared network
podman network create dcim-net

# Create a named volume for shared images
podman volume create device_images_data
```

**2. Run Backend**
```bash
podman run -d --name backend \
  --network dcim-net \
  -v device_images_data:/app/static/device_images \
  -e DATABASE_URL="..." \
  dcim-backend:latest
```

**3. Run Nginx with Shared Volume & SSL**
Mount the named volume for images (read-only) and your host SSL directory.

```bash
podman run -d --name nginx \
  --network dcim-net \
  -p 80:80 -p 443:443 \
  -v device_images_data:/app/static/device_images:ro \
  -v /path/to/host/certs:/etc/nginx/ssl:ro \
  dcim-nginx:latest
```

**Note:**
- **Images**: The `-v device_images_data:...` flag ensures Nginx sees the files the backend uploads.
- **SSL**: The `-v /path/to/host/certs:...` flag mounts your keys/certs into the container.
- **DNS**: In the `dcim-net` network, Nginx can reach the backend at `http://backend:8000`. Ensure your Nginx config (`backend.conf`) uses `server backend:8000`.

---

## Database Guide

### Oracle Setup
The project uses `gvenzl/oracle-xe`, a lightweight Oracle 21c/18c XE image.
- **Host**: `localhost`
- **Port**: `1521`
- **SID**: `ORCLPDB1`
- **System User**: `system` / `Oracle123`
- **App User**: `dcim` / `dcim123`

### 2. Using External / Remote Oracle Database

If you have an existing Oracle DB (e.g., Exadata, RDS), you don't need the local container.

1.  **Export the Connection String**:
    Set the `DATABASE_URL` environment variable. This tells the Backend, Alembic, and Seed scripts where to connect.

    ```bash
    # Format: oracle+oracledb://user:password@host:port/?service_name=SERVICE
    export DATABASE_URL="oracle+oracledb://dcim:MySecurePass@192.168.1.50:1521/?service_name=ORCLPDB_PROD"
    ```

2.  **Run Migrations**:
    ```bash
    make migrate-up
    ```
    *Note: The user specified in `DATABASE_URL` must have permissions to create tables/objects in the `dcim` schema.*

**2. Verify Connectivity**
Ensure your application server can reach the database port (default 1521) on the remote VM.
```bash
telnet 192.168.1.50 1521
```

**3. Run Migrations & Seeds Remotely**
Once configured, your local tools will operation against the remote DB:
```bash
# Create schema (requires system/admin credentials in DB_URL if not already created)
make create-schema 

# Or assuming schema exists, just run migrations
make migrate-up

# Seed data
make seed-data
```

### Schema Modelling & Migrations
We use **Alembic** (`dcim_alembic_db_migration`) for schema migrations.

**Workflow: Adding a New Table**
1.  **Define Model**: Add SQLAlchemy model in `dcim_backend_fastapi/app/models/entity_models.py`.
2.  **Generate Migration**:
    ```bash
    make migrate-create MESSAGE="add new table"
    ```
3.  **Apply Migration**:
    ```bash
    make migrate-up
    ```

### Database Hierarchy
The DCIM infrastructure is modeled using a strict hierarchical structure. This ensures that every asset has a defined physical location.

```mermaid
erDiagram
    LOCATION ||--|{ BUILDING : contains
    BUILDING ||--|{ WING : contains
    WING ||--|{ FLOOR : contains
    FLOOR ||--|{ DATACENTER : contains
    DATACENTER ||--|{ RACK : contains
    RACK ||--|{ DEVICE : mounts

    LOCATION {
        int id
        string name
    }
    BUILDING {
        int id
        string name
        int location_id
    }
    WING {
        int id
        string name
        int building_id
    }
    FLOOR {
        int id
        string name
        int wing_id
    }
    DATACENTER {
        int id
        string name
        int floor_id
    }
    RACK {
        int id
        string name
        int datacenter_id
    }
    DEVICE {
        int id
        string name
        int rack_id
    }
```

### Data Seeding
Seed data is defined in `dcim_alembic_db_migration/db_scripts/seed_dcim.sql`.
- **Apply**: `make seed-data`
- **Clear**: `make clear-seed` (Deletes data from all tables respecting FKs)

### Manual Seed & Migration Workflows
For complex scenarios (e.g., inside containers):

**Manual Alebmic:**
```bash
cd dcim_alembic_db_migration
source venv/bin/activate
export DB_URL="oracle+oracledb://user:pass@host:1521/?service_name=ORCLPDB1"
alembic upgrade head
alembic downgrade -1
```

**Manual Docker Seeding:**
```bash
# Copy seed file to container
docker cp dcim_alembic_db_migration/db_scripts/seed_dcim.sql oracle19.3:/tmp/seed_dcim.sql

# Execute inside container
docker exec -it oracle19.3 sqlplus DCIM/123456@//localhost:1521/dcim_dev_db @/tmp/seed_dcim.sql
```

---

## Backend Development

### Structure
- **`app/main.py`**: Entry point.
- **`app/models`**: Database tables (SQLAlchemy).
- **`app/schemas`**: Pydantic models.
- **`app/dcim/routers`**: API endpoints.

### Authentication & Tokens
- **Login**: `POST /api/dcim/login` -> Returns Access (1h) & Refresh (24h) tokens.
- **Refresh**: `POST /api/dcim/refresh` -> Uses refresh token to rotate keys.
- **Logout**: `POST /api/dcim/logout` -> Invalidates tokens server-side.
- **Secrets**: Configured via `JWT_SECRET_KEY`, `ACCESS_TOKEN_EXPIRE_SECONDS`, etc.

### Logging System (Deep Dive)
The backend features a comprehensive automated logging middleware.

**Automatic Logging:**
Every request is logged with:
- **Request ID** (UUID, included in response `X-Request-ID`)
- **Latency** (ms)
- **User ID** (if authenticated)
- **Query/Body** (redacted for sensitive fields)

**Configuration:**
```bash
export ENVIRONMENT=dev        # 'dev' (debug logs) or 'prod' (json info logs)
export LOG_FORMAT=json        # 'json' or 'text'
export LOG_FILE=logs/app.log  # Optional file output
```

**Usage in Code:**
You do **not** need to pass request IDs manually. The logger handles context.
```python
from app.core.logger import app_logger

@router.get("/items/{id}")
def get_item(id: int):
    # Log entry will automatically include request_id, method, path
    app_logger.info("Fetching item", extra={"item_id": id})
    
    try:
        # Business logic...
    except Exception as e:
        # Logs stack trace with correct request context
        app_logger.error("Failed to fetch", extra={"error": str(e)}, exc_info=True)
```

---

## Frontend Development

Built with **Angular 19+** and **Angular Material**.

- **Structure**:
  - `src/app/core/`: Singleton services.
  - `src/app/shared/`: Reusable components.
  - `src/app/features/`: Feature modules.
- **Linting & Style**:
  - Strict TypeScript mode.
  - SCSS for styling.
  - `npm run build` for production artifacts.

---

## Environment Variables

Create a `.env` file to override defaults.

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `oracle+oracledb://...` | Connection for App |
| `DATABASE_URL` | `oracle+oracledb://...` | Database Connection String (Backend/Alembic) |
| `JWT_SECRET_KEY` | `your-secret-key` | Auth signing key |
| `ENVIRONMENT` | `dev` | `dev` vs `prod` |
| `PIP_INDEX_URL` | (Public PyPI) | Custom PyPI mirror |
| `NPM_REGISTRY` | (Public NPM) | Custom NPM registry |

---

## Makefile Commands

Detailed reference for `make` commands.

### Service Management
| Command | Description |
|---------|-------------|
| `make backend` | Start Backend (localhost:8000) |
| `make frontend` | Start Frontend (localhost:4200) |
| `make run-all` | Start Both |
| `make stop-backend` | Stop Backend |
| `make stop-frontend` | Stop Frontend |

### Installation
| Command | Description |
|---------|-------------|
| `make install-backend` | Install Python deps |
| `make install-frontend` | Install Node deps |
| `make install-backend PIP_INDEX_URL=...` | Custom PyPI install |

### Database & Migrations
| Command | Description |
|---------|-------------|
| `make create-schema` | Init DCIM user & schema |
| `make migrate-up` | Apply migrations (upgrade head) |
| `make migrate-down` | Rollback last migration |
| `make migrate-status` | Show migration version |
| `make migrate-create MESSAGE="..."` | New migration file |
| `make seed-data` | Seed sample data |
| `make clear-seed` | Clear sample data |
| `make cleanup-tables` | Emergency table cleanup |

### Oracle Docker
| Command | Description |
|---------|-------------|
| `make oracle-setup` | First-time setup |
| `make oracle-up` | Start container |
| `make oracle-down` | Stop container |
| `make oracle-logs` | View logs |
| `make oracle-shell` | Shell into container |

---

## API Documentation

The backend provides auto-generated, interactive API documentation adhering to the OpenAPI 3.0 standard.

### 1. Interactive Docs (Swagger UI)
**URL**: [http://localhost:8000/docs](http://localhost:8000/docs)

Swagger UI allows you to explore endpoints and test them directly from your browser.

**How to Start:**
1.  Ensure the backend is running (`make backend`).
2.  Navigate to `http://localhost:8000/docs`.

**How to Use:**
1.  **Authorize**: Click the "Authorize" button at the top right.
2.  **Login**:
    - Use the `POST /api/dcim/login` endpoint to get an `access_token`.
    - Copy the token string (without quotes).
    - Paste it into the "Authorize" box (Value: `Bearer <your_token>`).
    - Click "Authorize" and then "Close".
    - *Note: The authorization state is persisted across browser refreshes.*
3.  **Execute Requests**:
    - Click on an endpoint row to expand it.
    - Click **"Try it out"**.
    - Fill in parameters or request body (if required).
    - Click **"Execute"**.
    - View the real-time response, status code, and headers.

### 2. Alternative Docs (ReDoc)
**URL**: [http://localhost:8000/redoc](http://localhost:8000/redoc)

ReDoc offers a more structured, readable presentation ideal for browsing and sharing documentation. It focuses on response models and examples rather than interactivity.

### 3. Raw OpenAPI Schema
**URL**: [http://localhost:8000/openapi.json](http://localhost:8000/openapi.json)

The raw JSON schema description of the API. Useful for:
- Importing into Postman (Import -> Link -> paste URL).
- Generating client SDKs (using OpenAPITools).

### 4. Key Endpoints Overview

| Category | Base Path | Description |
|----------|-----------|-------------|
| **Auth** | `/api/dcim` | `login`, `logout`, `refresh` tokens |
| **Sites** | `/api/dcim/sites` | Manage data center sites |
| **Locations**| `/api/dcim/locations` | Hierarchy (Building/Floor/Room) |
| **Racks** | `/api/dcim/racks` | Rack management & visualization |
| **Devices** | `/api/dcim/devices` | Server/Device inventory |
| **Health** | `/health` | System status & DB connectivity check |

---

## Troubleshooting

### Services won't start
1. Check ports: `ss -tuln | grep -E ":(8000|4200)"`
2. Re-install deps: `make install-backend && make install-frontend`

### Migration errors
1. Verify `DB_URL` env var.
2. Check `make migrate-history`.
3. If partial failing state: `make cleanup-tables` then `make migrate-up`.

### Artifactory/Repository Issues
- **Verify URLs**: `curl -I <pypi-mirror-url>`
- **Auth**: Check `~/.pip/pip.conf` or `.npmrc` for valid tokens.
- **Verbose Install**: `make install-backend PIP_INDEX_URL=... 2>&1 | tail -20`

### Clean Installation
To start fresh:
```bash
make clean
make install-backend
make install-frontend
```
