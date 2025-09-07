#!/usr/bin/env python3

import subprocess
import json
import requests
import os

# Get authentication token
def get_access_token():
    try:
        gcloud_token = subprocess.check_output(
            ["gcloud", "auth", "print-access-token", "-q"]
        ).decode().strip()
        return gcloud_token
    except Exception as e:
        print(f"Error getting token: {e}")
        return None

# Direct endpoint test
def test_direct_endpoint():
    token = get_access_token()
    if not token:
        return
        
    url = "https://mg-endpoint-c1faa32b-3362-41ff-84ea-80a9392a3cc2.us-central1-255766800726.prediction.vertexai.goog/v1beta1/projects/255766800726/locations/us-central1/endpoints/mg-endpoint-c1faa32b-3362-41ff-84ea-80a9392a3cc2:predict"
    
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    data = {
        "instances": [
            {
                "prompt": "What is the weather like in San Francisco?",
                "max_tokens": 100
            }
        ]
    }
    
    response = requests.post(url, headers=headers, json=data)
    print("Response status:", response.status_code)
    print("Response:", response.json())

if __name__ == "__main__":
    test_direct_endpoint()