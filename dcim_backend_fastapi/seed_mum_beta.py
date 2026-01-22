import requests
import json
import random

BASE_URL = "http://localhost:8000"
LOGIN_URL = f"{BASE_URL}/api/dcim/login"
LIST_RACKS_URL = f"{BASE_URL}/api/dcim/list?entity=racks"
BULK_UPLOAD_URL = f"{BASE_URL}/api/dcim/bulk-upload?entity_type=racks"
LIST_DCS_URL = f"{BASE_URL}/api/dcim/hierarchy"

# efficient admin credentials
USERNAME = "admin"
PASSWORD = "password"

def get_token():
    payload = {"username": USERNAME, "password": PASSWORD}
    try:
        response = requests.post(LOGIN_URL, json=payload)
        response.raise_for_status()
        return response.json()["access_token"]
    except Exception as e:
        print(f"Login failed: {e}")
        return None

def get_all_datacenters(token):
    headers = {"Authorization": f"Bearer {token}"}
    try:
        resp = requests.get(LIST_DCS_URL, headers=headers)
        resp.raise_for_status()
        data = resp.json()
        
        dcs = []
        def traverse(nodes):
            for node in nodes:
                if node.get('type') == 'Datacenter' or 'DC' in node.get('name', ''):
                    # Check type strictly first, fallback to name heuristic if needed.
                    if node.get('type') == 'Datacenter':
                         dcs.append(node.get('name'))
                
                if node.get('children'):
                    traverse(node['children'])
        
        if isinstance(data, list):
            traverse(data)
        else:
            traverse([data])
            
        return list(set(dcs))
    except Exception as e:
        print(f"Failed to hierarchy: {e}")
        return []
import io
import csv
import random

def generate_csv_content(dc_name, count=66):
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["name", "height", "width", "depth", "datacenter_name", "status"])
    
    # Batch All 2: 601-600+count
    for i in range(601, 601 + count):
        writer.writerow([
            f"RACK-{dc_name}-{i:04d}",
            42,
            600,
            1000,
            dc_name,
            random.choice(["active", "active", "active", "maintenance", "inactive"])
        ])
    return output.getvalue()


def main():
    token = get_token()
    if not token:
        return

    print("Fetching all datacenters...")
    dcs = get_all_datacenters(token)
    print(f"Found {len(dcs)} datacenters: {dcs}")
    
    for dc_name in dcs:
        print(f"Seeding {dc_name}...")
        try:
            # Generate 50 racks (IDs 500-550)
            csv_content = generate_csv_content(dc_name, 50)
            headers = {"Authorization": f"Bearer {token}"}
            files = {'file': (f'racks_{dc_name}.csv', csv_content, 'text/csv')}
            
            resp = requests.post(BULK_UPLOAD_URL, files=files, headers=headers)
            if resp.status_code in [200, 201, 202]:
                print(f"  -> Success for {dc_name}")
            else:
                print(f"  -> Failed for {dc_name}: {resp.status_code}")
        except Exception as e:
            print(f"  -> Error for {dc_name}: {e}")

if __name__ == "__main__":
    main()
