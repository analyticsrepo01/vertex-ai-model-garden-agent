#!/usr/bin/env python3
"""
Vertex AI Model Garden Agent Integration - Endpoint Discovery

Author: Saurabh
License: MIT
Version: 1.0.0

This module provides automatic endpoint discovery for Vertex AI Model Garden endpoints.
It eliminates the need for hardcoded project IDs, endpoint URLs, and manual configuration
by automatically discovering and configuring available Model Garden endpoints.

Classes:
    EndpointDiscovery: Main class for discovering and managing endpoints

Key Features:
    - Automatic project ID and region detection
    - Model Garden endpoint discovery and filtering
    - Endpoint health checking and connectivity testing
    - Configuration generation for agents
    - Authentication token management

Usage:
    from endpoint_discovery import EndpointDiscovery
    
    discovery = EndpointDiscovery()
    endpoints = discovery.list_endpoints(filter_model_garden=True)
    latest = discovery.get_latest_model_garden_endpoint()
    config = discovery.generate_model_config(latest)
"""

import os
import subprocess
import json
import logging
from typing import Dict, List, Optional, Tuple
from google.cloud import aiplatform
import google.auth

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class EndpointDiscovery:
    """Discovers and manages Vertex AI Model Garden endpoints automatically."""
    
    def __init__(self, region: Optional[str] = None):
        """
        Initialize the endpoint discovery.
        
        Args:
            region: Optional region override. If not provided, uses environment or defaults to us-central1
        """
        self.project_id = self._get_project_id()
        self.region = region or self._get_region()
        self.project_number = self._get_project_number()
        
        # Initialize Vertex AI
        aiplatform.init(project=self.project_id, location=self.region)
        
        logger.info(f"Initialized for project: {self.project_id} ({self.project_number}) in region: {self.region}")
    
    def _get_project_id(self) -> str:
        """Get the current Google Cloud project ID."""
        try:
            # Try environment variable first
            if "GOOGLE_CLOUD_PROJECT" in os.environ:
                return os.environ["GOOGLE_CLOUD_PROJECT"]
            
            # Try gcloud config
            result = subprocess.run(
                ["gcloud", "config", "get-value", "project"],
                capture_output=True,
                text=True,
                check=True
            )
            return result.stdout.strip()
        except Exception as e:
            raise RuntimeError(f"Could not determine project ID: {e}")
    
    def _get_region(self) -> str:
        """Get the current region."""
        # Try environment variable first
        if "GOOGLE_CLOUD_REGION" in os.environ:
            return os.environ["GOOGLE_CLOUD_REGION"]
        
        # Default region for Vertex AI
        return "us-central1"
    
    def _get_project_number(self) -> str:
        """Get the project number from project ID."""
        try:
            result = subprocess.run(
                ["gcloud", "projects", "describe", self.project_id, "--format=value(projectNumber)"],
                capture_output=True,
                text=True,
                check=True
            )
            return result.stdout.strip()
        except Exception as e:
            logger.warning(f"Could not get project number: {e}")
            return self.project_id
    
    def list_endpoints(self, filter_model_garden: bool = True) -> List[Dict]:
        """
        List all endpoints in the project.
        
        Args:
            filter_model_garden: If True, only return Model Garden endpoints
            
        Returns:
            List of endpoint information dictionaries
        """
        try:
            endpoints = aiplatform.Endpoint.list()
            endpoint_info = []
            
            for endpoint in endpoints:
                info = {
                    "name": endpoint.display_name,
                    "resource_name": endpoint.resource_name,
                    "endpoint_id": endpoint.name,
                    "region": endpoint.location,
                    "create_time": str(endpoint.create_time),
                    "is_model_garden": self._is_model_garden_endpoint(endpoint),
                    "base_url": self._get_endpoint_base_url(endpoint)
                }
                
                if not filter_model_garden or info["is_model_garden"]:
                    endpoint_info.append(info)
            
            return endpoint_info
            
        except Exception as e:
            logger.error(f"Error listing endpoints: {e}")
            return []
    
    def _is_model_garden_endpoint(self, endpoint) -> bool:
        """Check if an endpoint is a Model Garden endpoint."""
        # Model Garden endpoints typically have names starting with 'mg-endpoint-'
        return endpoint.display_name.startswith("mg-endpoint-") or endpoint.name.startswith("mg-endpoint-")
    
    def _get_endpoint_base_url(self, endpoint) -> str:
        """Generate the base URL for an endpoint."""
        endpoint_id = endpoint.name
        
        # Check if it's a dedicated endpoint
        if hasattr(endpoint.gca_resource, 'dedicated_endpoint_enabled') and endpoint.gca_resource.dedicated_endpoint_enabled:
            return f"https://{endpoint.gca_resource.dedicated_endpoint_dns}/v1beta1/{endpoint.resource_name}"
        else:
            return f"https://{self.region}-aiplatform.googleapis.com/v1beta1/{endpoint.resource_name}"
    
    def get_latest_model_garden_endpoint(self) -> Optional[Dict]:
        """Get the most recently created Model Garden endpoint."""
        endpoints = self.list_endpoints(filter_model_garden=True)
        
        if not endpoints:
            logger.warning("No Model Garden endpoints found")
            return None
        
        # Sort by creation time and get the latest
        latest = max(endpoints, key=lambda x: x["create_time"])
        logger.info(f"Latest Model Garden endpoint: {latest['name']}")
        return latest
    
    def get_endpoint_by_name(self, name: str) -> Optional[Dict]:
        """Get endpoint information by display name."""
        endpoints = self.list_endpoints(filter_model_garden=False)
        
        for endpoint in endpoints:
            if endpoint["name"] == name:
                return endpoint
        
        logger.warning(f"Endpoint with name '{name}' not found")
        return None
    
    def generate_model_config(self, endpoint_info: Dict) -> Dict:
        """Generate model configuration for the endpoint."""
        return {
            "endpoint_id": endpoint_info["endpoint_id"],
            "project_id": self.project_id,
            "project_number": self.project_number,
            "region": self.region,
            "base_url": endpoint_info["base_url"],
            "model_name": f"vertex_ai/openai/{endpoint_info['endpoint_id']}",
            "resource_name": endpoint_info["resource_name"]
        }
    
    def get_auth_token(self) -> str:
        """Get the current authentication token."""
        try:
            result = subprocess.run(
                ["gcloud", "auth", "print-access-token", "-q"],
                capture_output=True,
                text=True,
                check=True
            )
            return result.stdout.strip()
        except Exception as e:
            logger.error(f"Could not get auth token: {e}")
            raise
    
    def test_endpoint_connectivity(self, endpoint_info: Dict) -> bool:
        """Test if an endpoint is accessible and responding."""
        try:
            import requests
            
            token = self.get_auth_token()
            headers = {
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json"
            }
            
            # Simple health check - try to get endpoint info
            test_url = f"{endpoint_info['base_url']}"
            
            # For Model Garden endpoints, try a simple prediction
            if endpoint_info.get("is_model_garden"):
                predict_url = f"https://{self.region}-aiplatform.googleapis.com/v1/{endpoint_info['resource_name']}:predict"
                test_data = {
                    "instances": [{"prompt": "Hello", "max_tokens": 10}]
                }
                
                response = requests.post(predict_url, headers=headers, json=test_data, timeout=30)
                return response.status_code in [200, 400]  # 400 might be format error but endpoint is responding
            
            return True
            
        except Exception as e:
            logger.warning(f"Endpoint connectivity test failed: {e}")
            return False

def main():
    """Main function to demonstrate endpoint discovery."""
    try:
        # Initialize discovery
        discovery = EndpointDiscovery()
        
        print(f"Project ID: {discovery.project_id}")
        print(f"Project Number: {discovery.project_number}")
        print(f"Region: {discovery.region}")
        print("-" * 50)
        
        # List all Model Garden endpoints
        print("Model Garden Endpoints:")
        endpoints = discovery.list_endpoints(filter_model_garden=True)
        
        if not endpoints:
            print("No Model Garden endpoints found.")
            return
        
        for i, endpoint in enumerate(endpoints, 1):
            print(f"{i}. {endpoint['name']}")
            print(f"   ID: {endpoint['endpoint_id']}")
            print(f"   Created: {endpoint['create_time']}")
            print(f"   Base URL: {endpoint['base_url']}")
            
            # Test connectivity
            is_healthy = discovery.test_endpoint_connectivity(endpoint)
            print(f"   Status: {'✓ Healthy' if is_healthy else '✗ Not responding'}")
            print()
        
        # Get the latest endpoint for configuration
        latest_endpoint = discovery.get_latest_model_garden_endpoint()
        if latest_endpoint:
            print("=" * 50)
            print("CONFIGURATION FOR LATEST ENDPOINT:")
            config = discovery.generate_model_config(latest_endpoint)
            
            for key, value in config.items():
                print(f"{key.upper()}: {value}")
            
            # Generate environment variables
            print("\nEnvironment Variables:")
            print(f"export VERTEX_PROJECT_ID='{config['project_id']}'")
            print(f"export VERTEX_PROJECT_NUMBER='{config['project_number']}'")
            print(f"export VERTEX_REGION='{config['region']}'")
            print(f"export VERTEX_ENDPOINT_ID='{config['endpoint_id']}'")
            print(f"export VERTEX_MODEL_NAME='{config['model_name']}'")
            print(f"export VERTEX_BASE_URL='{config['base_url']}'")
            
    except Exception as e:
        logger.error(f"Error in main: {e}")
        raise

if __name__ == "__main__":
    main()