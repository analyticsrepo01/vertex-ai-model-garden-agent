#!/usr/bin/env python3

import asyncio
import os
import subprocess
import json
import requests
import time
from google.genai import types
from google.adk.sessions import InMemorySessionService
from google.adk.tools import FunctionTool

# Constants
APP_NAME = "weather_agent"
USER_ID = "test_user"
SESSION_ID = "test_session"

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
        response = requests.post(url, headers=headers, json=data)
        
        if response.status_code != 200:
            return f"API call failed: {response.status_code} - {response.text}"
        
        result = response.json()
        if "predictions" in result and result["predictions"]:
            return result["predictions"][0]
        
        return "No predictions in response"
    except Exception as e:
        return f"Error calling endpoint: {str(e)}"

def simple_agent_interaction(user_query: str) -> str:
    """Simple agent that can use tools"""
    
    # Check if user is asking about weather
    if "weather" in user_query.lower():
        # Extract city if mentioned
        city = "San Francisco"  # Default
        if "sf" in user_query.lower() or "san francisco" in user_query.lower():
            city = "San Francisco"
        
        # Get weather using tool
        weather_info = get_weather(city)
        
        # Create prompt with tool result
        prompt = f"""User asked: {user_query}

I used the get_weather tool and got: {weather_info}

Please provide a helpful response incorporating this weather information."""
        
        # Get response from LLM
        response = call_vertex_endpoint(prompt)
        return response
    else:
        # Direct query to LLM
        response = call_vertex_endpoint(user_query)
        return response

def main():
    print("Simple Weather Agent Test")
    print("=" * 50)
    
    # Test query
    query = "What is the weather in San Francisco?"
    print(f"User Query: {query}")
    print("\n" + "=" * 50)
    
    # Get response
    start_time = time.time()
    response = simple_agent_interaction(query)
    end_time = time.time()
    
    print(f"Agent Response:\n{response}")
    print(f"\nResponse time: {(end_time - start_time)*1000:.1f} ms")

if __name__ == "__main__":
    main()