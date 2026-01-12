#!/usr/bin/env python3
"""
FCC Debug - Check specific failing endpoints
"""

import requests
import json

def debug_fcc_endpoints():
    base_url = "https://energycert-portal.preview.emergentagent.com"
    
    # Login as admin
    login_data = {
        "email": "admin@st-energy.gov.my",
        "password": "Admin@123"
    }
    
    response = requests.post(f"{base_url}/api/auth/login", json=login_data)
    if response.status_code != 200:
        print("Failed to login as admin")
        return
    
    admin_token = response.json()['access_token']
    headers = {'Authorization': f'Bearer {admin_token}'}
    
    # Test FCC dashboard stats
    print("Testing FCC Dashboard Stats...")
    response = requests.get(f"{base_url}/api/staff/fcc/dashboard-stats", headers=headers)
    print(f"Dashboard stats response: {response.status_code}")
    print(f"Dashboard stats data: {response.text}")
    
    # Test FCC applications list
    print("\nTesting FCC Applications List...")
    response = requests.get(f"{base_url}/api/staff/fcc/applications", headers=headers)
    print(f"Applications list response: {response.status_code}")
    if response.status_code == 200:
        apps = response.json().get('applications', [])
        print(f"Found {len(apps)} applications")
        if apps:
            app_id = apps[0]['id']
            print(f"Testing application details for ID: {app_id}")
            
            # Test application details
            response = requests.get(f"{base_url}/api/staff/fcc/applications/{app_id}", headers=headers)
            print(f"Application details response: {response.status_code}")
            print(f"Application details data: {response.text}")

if __name__ == "__main__":
    debug_fcc_endpoints()