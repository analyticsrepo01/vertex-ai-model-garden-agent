#!/usr/bin/env python3

import asyncio
import os
import subprocess
import datetime
from zoneinfo import ZoneInfo
from google.genai import types
from google.adk.agents import Agent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.tools import FunctionTool
from google.adk.models.lite_llm import LiteLlm

# Set environment variables for Vertex AI
os.environ["VERTEXAI_PROJECT"] = "255766800726"
os.environ["VERTEXAI_LOCATION"] = "us-central1"
os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "True"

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

async def main():
    # Get authentication token
    auth_token = get_access_token()
    if not auth_token:
        print("Failed to get authentication token")
        return

    auth_headers = {"Authorization": f"Bearer {auth_token}"}

    # Create a session to store conversations
    session_service = InMemorySessionService()
    session = await session_service.create_session(
        app_name=APP_NAME, user_id=USER_ID, session_id=SESSION_ID
    )

    # Create agent - try with dedicated endpoint URL format
    try:
        root_agent = Agent(
            model=LiteLlm(
                model="openai/gemma-3-27b-it",
                api_base="https://mg-endpoint-c1faa32b-3362-41ff-84ea-80a9392a3cc2.us-central1-255766800726.prediction.vertexai.goog/v1",
                api_key=auth_token,
                extra_headers=auth_headers
            ),
            name="weather_agent",
            description="Provides weather information for specific cities.",
            instruction="You are a helpful weather assistant. "
                        "When the user asks for the weather in a specific city, "
                        "use the 'get_weather' tool to find the information. "
                        "After using tools, provide a natural language response incorporating the results.",
            tools=[FunctionTool(func=get_weather)]
        )
    except Exception as e:
        print(f"Error creating agent: {e}")
        return

    # Create the runner to run the agent locally
    runner = Runner(
        agent=root_agent,
        app_name=APP_NAME,
        session_service=session_service
    )

    # Test the agent
    query = "What is the weather in San Francisco?"
    print("Testing agent with query:", query)
    
    content = types.Content(role='user', parts=[types.Part(text=query)])
    events = runner.run(user_id=USER_ID, session_id=SESSION_ID, new_message=content)
    
    # Process and print results
    for event in events:
        if event.is_final_response():
            final_response = event.content.parts[0].text if event.content.parts else "No content available"
            print(f'>>> Final Response:\n{final_response}')
            break
    else:
        print("No final response received")

if __name__ == "__main__":
    asyncio.run(main())