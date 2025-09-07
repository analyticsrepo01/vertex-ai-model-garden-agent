#!/usr/bin/env python3

import datetime
import importlib
import os
import uuid
from typing import Tuple
import zoneinfo
from google.cloud import aiplatform

import google.auth
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_openai import ChatOpenAI
from vertexai.preview import reasoning_engines
from vertexai import agent_engines
import vertexai

import subprocess
import requests
import asyncio
import json
import time
from google.genai import types
from google.adk.sessions import InMemorySessionService

# Setup constants
BUCKET_URI = "gs://avatar-bucket-notebook"  
REGION = "us-central1"  

models, endpoints = {}, {}

# Get the default cloud project id.
PROJECT_ID = os.environ["GOOGLE_CLOUD_PROJECT"]

# Get the default region for launching jobs.
if not REGION:
    if not os.environ.get("GOOGLE_CLOUD_REGION"):
        raise ValueError(
            "REGION must be set. See"
            " https://cloud.google.com/vertex-ai/docs/general/locations for"
            " available cloud locations."
        )
    REGION = os.environ["GOOGLE_CLOUD_REGION"]

# Enable the Vertex AI API and Compute Engine API, if not already.
print("Enabling Vertex AI API and Compute Engine API.")

# Cloud Storage bucket for storing the experiment artifacts.
# A unique GCS bucket will be created for the purpose of this notebook. If you
# prefer using your own GCS bucket, change the value yourself below.
now = datetime.datetime.now().strftime("%Y%m%d%H%M%S")
BUCKET_NAME = "/".join(BUCKET_URI.split("/")[:3])

if BUCKET_URI is None or BUCKET_URI.strip() == "" or BUCKET_URI == "gs://":
    BUCKET_URI = f"gs://{PROJECT_ID}-tmp-{now}-{str(uuid.uuid4())[:4]}"
    BUCKET_NAME = "/".join(BUCKET_URI.split("/")[:3])
    # ! gsutil mb -l {REGION} {BUCKET_URI}
else:
    assert BUCKET_URI.startswith("gs://"), "BUCKET_URI must start with `gs://`."
    # shell_output = ! gsutil ls -Lb {BUCKET_NAME} | grep "Location constraint:" | sed "s/Location constraint://"
    # bucket_region = shell_output[0].strip().lower()
    # if bucket_region != REGION:
    #     raise ValueError(
    #         "Bucket region %s is different from notebook region %s"
    #         % (bucket_region, REGION)
    #     )
print(f"Using this GCS Bucket: {BUCKET_URI}")

# Define session constants
APP_NAME = "weather_agent"
USER_ID = "test_user"
SESSION_ID = "test_session"

# Define the query
query = "What is the weather in San Francisco?"

# Add pprint_events function for pretty printing
def pprint_events(response_text):
    """Pretty print agent response"""
    start_time = time.time()
    elapsed_time_ms = round((time.time() - start_time) * 1000, 3)
    print(f'>>> Final Response ({elapsed_time_ms} ms):\n{response_text}')
    print("-" * 30)

def get_access_token():
    """Get GCloud access token"""
    try:
        gcloud_token = subprocess.check_output(
            ["gcloud", "auth", "print-access-token", "-q"]
        ).decode().strip()
        return gcloud_token
    except Exception as e:
        print(f"Warning: Could not get gcloud token - {e}")
        return None

def call_vertex_endpoint(prompt: str, max_tokens: int = 1000) -> str:
    """Direct call to Vertex AI endpoint"""
    token = get_access_token()
    if not token:
        return "Error: Could not get authentication token"
    
    url = "https://mg-endpoint-c1faa32b-3362-41ff-84ea-80a9392a3cc2.us-central1-255766800726.prediction.vertexai.goog/v1beta1/projects/255766800726/locations/us-central1/endpoints/mg-endpoint-c1faa32b-3362-41ff-84ea-80a9392a3cc2:predict"
    
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    data = {
        "instances": [
            {
                "prompt": prompt,
                "max_tokens": max_tokens
            }
        ]
    }
    
    try:
        response = requests.post(url, headers=headers, json=data, timeout=30)
        
        if response.status_code != 200:
            return f"API call failed: {response.status_code} - {response.text}"
        
        result = response.json()
        if "predictions" in result and result["predictions"]:
            return result["predictions"][0]
        
        return "No predictions in response"
    except Exception as e:
        return f"Error calling endpoint: {str(e)}"

# Define weather function for the agent tools
def get_weather(city: str) -> str:
    """Simulates a web search. Use it get information on weather.

    Args:
        city: A string containing the location to get weather information for.

    Returns:
        A string with the simulated weather information for the queried city.
    """
    if "sf" in city.lower() or "san francisco" in city.lower():
        return "It's 70 degrees and foggy."
    return "It's 80 degrees and sunny."

class WorkingAgent:
    """A working agent that uses direct API calls"""
    
    def __init__(self):
        self.name = "weather_agent"
        self.tools = {"get_weather": get_weather}
    
    def run(self, user_query: str) -> str:
        """Process user query and return response"""
        
        # Check if user is asking about weather
        if "weather" in user_query.lower():
            # Extract city if mentioned
            city = "San Francisco"  # Default
            if "sf" in user_query.lower() or "san francisco" in user_query.lower():
                city = "San Francisco"
            
            # Use the get_weather tool
            weather_info = self.tools["get_weather"](city)
            
            # Create prompt with tool result
            prompt = f"""You are a helpful weather assistant. The user asked: {user_query}

I used the get_weather tool and got: {weather_info}

Please provide a helpful, natural language response incorporating this weather information. Be friendly and conversational."""
            
        else:
            # Direct query to LLM
            prompt = f"You are a helpful assistant. {user_query}"
        
        # Get response from LLM
        response = call_vertex_endpoint(prompt)
        return response

async def main():
    print("Testing agent with query:", query)
    
    # Create agent
    agent = WorkingAgent()
    
    # Test the agent
    start_time = time.time()
    response = agent.run(query)
    end_time = time.time()
    
    # Print results
    print(f"\n>>> Agent Response:")
    print(response)
    print(f"\n>>> Total time: {(end_time - start_time)*1000:.1f} ms")
    print("-" * 50)

# Run the main function
if __name__ == "__main__":
    asyncio.run(main())