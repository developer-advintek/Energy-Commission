#!/usr/bin/env python3
"""
FCC Test Only - Debug version
"""

import requests
import json
from datetime import datetime

def test_fcc_debug():
    base_url = "https://energycert-portal.preview.emergentagent.com"
    
    # Step 1: Create candidate
    print("Step 1: Creating candidate...")
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    candidate_email = f"fcc.debug.{timestamp}@example.com"
    
    registration_data = {
        "email": candidate_email,
        "password": "FCCTest123!",
        "first_name": "FCC",
        "last_name": "DebugCandidate",
        "phone": "+60123456789"
    }
    
    response = requests.post(f"{base_url}/api/auth/register", json=registration_data)
    print(f"Registration response: {response.status_code}")
    print(f"Registration data: {response.json()}")
    
    if response.status_code != 200:
        return
    
    reg_data = response.json()
    candidate_token = reg_data['access_token']
    
    # Always set active role for candidate (required for FCC endpoints)
    print("Setting active role to candidate...")
    role_data = {"role_type": "candidate"}
    headers = {'Authorization': f'Bearer {candidate_token}', 'Content-Type': 'application/json'}
    
    role_response = requests.post(f"{base_url}/api/auth/set-active-role", json=role_data, headers=headers)
    print(f"Role selection response: {role_response.status_code}")
    print(f"Role selection data: {role_response.json()}")
    
    if role_response.status_code == 200:
        candidate_token = role_response.json()['access_token']
        print("Active role set successfully!")
    else:
        print("Failed to set active role!")
        return
    
    # Step 2: Check user profile
    print("\nStep 2: Checking user profile...")
    headers = {'Authorization': f'Bearer {candidate_token}'}
    
    profile_response = requests.get(f"{base_url}/api/auth/me", headers=headers)
    print(f"Profile response: {profile_response.status_code}")
    profile_data = profile_response.json()
    print(f"Profile data: {json.dumps(profile_data, indent=2)}")
    
    # Step 3: Try to create FCC application
    print("\nStep 3: Creating FCC application...")
    fcc_data = {
        "foreign_country": "United Kingdom",
        "foreign_qualification": "Chartered Engineer (CEng)",
        "foreign_institution": "Institution of Mechanical Engineers",
        "qualification_date": "2020-06-15",
        "years_of_experience": 8,
        "target_competency_class": "A1"
    }
    
    headers = {'Authorization': f'Bearer {candidate_token}', 'Content-Type': 'application/json'}
    fcc_response = requests.post(f"{base_url}/api/candidate/fcc/applications", json=fcc_data, headers=headers)
    print(f"FCC application response: {fcc_response.status_code}")
    print(f"FCC application data: {fcc_response.text}")

if __name__ == "__main__":
    test_fcc_debug()