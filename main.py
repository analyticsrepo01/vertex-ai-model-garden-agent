#!/usr/bin/env python3
"""
Vertex AI Model Garden Agent Integration - Main Agent

Author: Saurabh
License: MIT
Version: 1.0.0

This module provides automatic agents with dynamic endpoint discovery for
Vertex AI Model Garden endpoints. It eliminates hardcoded project IDs and
endpoint URLs by automatically discovering and configuring available endpoints.

Classes:
    AutoAgent: Full-featured agent using ADK with automatic endpoint discovery
    DirectAPIAgent: Fallback agent using direct API calls

Usage:
    from main import AutoAgent
    
    agent = AutoAgent()
    response = agent.query("What's the weather in San Francisco?")
    print(response)
"""

import os
import asyncio
import json
import time
import logging
from typing import Dict, Any, Optional
from endpoint_discovery import EndpointDiscovery

# Import necessary packages
import google.auth
import requests
from google.genai import types
from google.adk.agents.llm_agent import LlmAgent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.models.lite_llm import LiteLlm
from google.adk.tools import FunctionTool

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Tool functions
def get_weather(city: str) -> str:
    """Simulates a web search. Use it get information on weather.

    Args:
        city: A string containing the location to get weather information for.

    Returns:
        A string with the simulated weather information for the queried city.
    """
    if "sf" in city.lower() or "san francisco" in city.lower():
        return "It's 70 degrees and foggy."
    elif "new york" in city.lower() or "nyc" in city.lower():
        return "It's 75 degrees and sunny."
    elif "london" in city.lower():
        return "It's 60 degrees and rainy."
    else:
        return "It's 80 degrees and sunny."

def get_current_time(city: str) -> str:
    """Simulates getting the current time for a city.

    Args:
        city: The name of the city to get the current time for.

    Returns:
        A string with the current time information.
    """
    import datetime
    import zoneinfo
    
    if "sf" in city.lower() or "san francisco" in city.lower():
        tz_identifier = "America/Los_Angeles"
    elif "new york" in city.lower() or "nyc" in city.lower():
        tz_identifier = "America/New_York"
    elif "london" in city.lower():
        tz_identifier = "Europe/London"
    else:
        return f"Sorry, I don't have timezone information for city: {city}."

    tz = zoneinfo.ZoneInfo(tz_identifier)
    now = datetime.datetime.now(tz)
    return (
        f"The current time for city {city} is"
        f" {now.strftime('%Y-%m-%d %H:%M:%S %Z%z')}"
    )

class AutoAgent:
    """Automatic agent that discovers and uses Model Garden endpoints dynamically."""
    
    def __init__(self, region: Optional[str] = None):
        """
        Initialize the agent with automatic endpoint discovery.
        
        Args:
            region: Optional region override
        """
        self.discovery = EndpointDiscovery(region)
        self.endpoint_config = None
        self.agent = None
        self.session_service = None
        self.runner = None
        
        # Initialize components
        self._discover_endpoint()
        self._create_agent()
        # Setup session will be done when first query is made
    
    def _discover_endpoint(self):
        """Discover and configure the Model Garden endpoint."""
        logger.info("Discovering Model Garden endpoints...")
        
        # Get the latest Model Garden endpoint
        endpoint_info = self.discovery.get_latest_model_garden_endpoint()
        
        if not endpoint_info:
            raise RuntimeError("No Model Garden endpoints found. Please deploy a model first.")
        
        self.endpoint_config = self.discovery.generate_model_config(endpoint_info)
        logger.info(f"Using endpoint: {self.endpoint_config['endpoint_id']}")
        
        # Test connectivity
        if not self.discovery.test_endpoint_connectivity(endpoint_info):
            logger.warning("Endpoint connectivity test failed, but proceeding anyway...")
    
    def _get_auth_headers(self) -> Dict[str, str]:
        """Get authentication headers."""
        token = self.discovery.get_auth_token()
        return {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}",
        }
    
    def _create_agent(self):
        """Create the LLM agent using the discovered endpoint."""
        try:
            # Setup environment variables for LiteLLM
            os.environ["VERTEXAI_PROJECT"] = self.endpoint_config["project_id"]
            os.environ["VERTEXAI_LOCATION"] = self.endpoint_config["region"]
            
            auth_headers = self._get_auth_headers()
            
            self.agent = LlmAgent(
                model=LiteLlm(
                    model=self.endpoint_config["model_name"],
                    extra_headers=auth_headers,
                ),
                name="auto_weather_agent",
                instruction=(
                    "You are a helpful AI assistant designed to provide accurate and useful "
                    "information about weather and time. When users ask about weather or time, "
                    "use the appropriate tools to get the information and provide a friendly response."
                ),
                description="Retrieves weather and current time using specific tools.",
                tools=[
                    FunctionTool(func=get_weather),
                    FunctionTool(func=get_current_time)
                ],
            )
            
            logger.info("Agent created successfully")
            
        except Exception as e:
            logger.error(f"Failed to create agent: {e}")
            raise
    
    async def _setup_session(self):
        """Setup session service and runner."""
        try:
            self.session_service = InMemorySessionService()
            
            # Create session
            self.session = await self.session_service.create_session(
                app_name="auto_weather_agent",
                user_id="user",
                session_id="session_1"
            )
            
            # Create runner
            self.runner = Runner(
                agent=self.agent,
                app_name="auto_weather_agent",
                session_service=self.session_service
            )
            
            logger.info("Session and runner setup complete")
            
        except Exception as e:
            logger.error(f"Failed to setup session: {e}")
            raise
    
    async def query(self, user_input: str) -> str:
        """
        Process a user query and return the response.
        
        Args:
            user_input: The user's question or request
            
        Returns:
            The agent's response
        """
        try:
            # Setup session if not already done
            if self.runner is None:
                await self._setup_session()
            
            start_time = time.time()
            
            # Create content
            content = types.Content(
                role='user', 
                parts=[types.Part(text=user_input)]
            )
            
            # Run the agent
            events = self.runner.run(
                user_id=self.session.user_id,
                session_id=self.session.id,
                new_message=content
            )
            
            # Process events
            response = self._process_events(events)
            
            elapsed_time = (time.time() - start_time) * 1000
            logger.info(f"Query processed in {elapsed_time:.1f}ms")
            
            return response
            
        except Exception as e:
            logger.error(f"Error processing query: {e}")
            return f"I encountered an error: {str(e)}"
    
    def _process_events(self, events) -> str:
        """Process agent events and extract the final response."""
        responses = []
        tool_calls = []
        tool_responses = []
        
        for event in events:
            if event.is_final_response():
                if event.content.parts:
                    final_response = event.content.parts[0].text
                    responses.append(final_response)
            
            function_calls = event.get_function_calls()
            if function_calls:
                for call in function_calls:
                    tool_calls.append(f"Called {call.name} with args: {call.args}")
            
            function_responses = event.get_function_responses()
            if function_responses:
                for response in function_responses:
                    tool_responses.append(f"{response.name}: {response.response}")
        
        # Combine all responses
        if responses:
            final_response = responses[-1]  # Get the last response
            
            # Add tool information if available for debugging
            if tool_calls or tool_responses:
                debug_info = []
                if tool_calls:
                    debug_info.extend(tool_calls)
                if tool_responses:
                    debug_info.extend(tool_responses)
                
                logger.debug(f"Tool activity: {'; '.join(debug_info)}")
            
            return final_response
        
        return "I couldn't generate a response."
    
    def get_config_info(self) -> Dict[str, Any]:
        """Get configuration information for debugging."""
        return {
            "endpoint_config": self.endpoint_config,
            "project_id": self.discovery.project_id,
            "project_number": self.discovery.project_number,
            "region": self.discovery.region
        }

# Direct API call fallback
class DirectAPIAgent:
    """Fallback agent that uses direct API calls to the endpoint."""
    
    def __init__(self, region: Optional[str] = None):
        self.discovery = EndpointDiscovery(region)
        endpoint_info = self.discovery.get_latest_model_garden_endpoint()
        
        if not endpoint_info:
            raise RuntimeError("No Model Garden endpoints found")
        
        self.endpoint_config = self.discovery.generate_model_config(endpoint_info)
        
    def call_endpoint(self, prompt: str, max_tokens: int = 1000) -> str:
        """Make a direct call to the Vertex AI endpoint."""
        try:
            token = self.discovery.get_auth_token()
            
            # Use the prediction endpoint
            url = f"https://{self.discovery.region}-aiplatform.googleapis.com/v1/{self.endpoint_config['resource_name']}:predict"
            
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
            
            response = requests.post(url, headers=headers, json=data, timeout=30)
            
            if response.status_code != 200:
                return f"API call failed: {response.status_code} - {response.text}"
            
            result = response.json()
            if "predictions" in result and result["predictions"]:
                return str(result["predictions"][0])
            
            return "No predictions in response"
            
        except Exception as e:
            return f"Error calling endpoint: {str(e)}"
    
    def query(self, user_input: str) -> str:
        """Process a query using direct API calls."""
        # Check if user is asking about weather
        if "weather" in user_input.lower():
            # Extract city
            city = "San Francisco"  # Default
            if "sf" in user_input.lower() or "san francisco" in user_input.lower():
                city = "San Francisco"
            elif "new york" in user_input.lower() or "nyc" in user_input.lower():
                city = "New York"
            elif "london" in user_input.lower():
                city = "London"
            
            # Get weather info
            weather_info = get_weather(city)
            
            # Create prompt with tool result
            prompt = f"""You are a helpful weather assistant. The user asked: {user_input}

I used the get_weather tool and got: {weather_info}

Please provide a helpful, natural language response incorporating this weather information. Be friendly and conversational."""
            
        elif "time" in user_input.lower():
            # Extract city for time
            city = "San Francisco"  # Default
            if "sf" in user_input.lower() or "san francisco" in user_input.lower():
                city = "San Francisco"
            elif "new york" in user_input.lower() or "nyc" in user_input.lower():
                city = "New York"
            elif "london" in user_input.lower():
                city = "London"
            
            # Get time info
            time_info = get_current_time(city)
            
            prompt = f"""You are a helpful assistant. The user asked: {user_input}

I used the get_current_time tool and got: {time_info}

Please provide a helpful, natural language response incorporating this time information."""
            
        else:
            # Direct query to LLM
            prompt = f"You are a helpful assistant. {user_input}"
        
        return self.call_endpoint(prompt)

async def main():
    """Main function to test the automatic agent."""
    try:
        print("🔍 Initializing Automatic Agent with Endpoint Discovery...")
        print("=" * 60)
        
        # Try the full ADK agent first
        try:
            agent = AutoAgent()
            
            # Show configuration
            config = agent.get_config_info()
            print(f"Project: {config['project_id']} ({config['project_number']})")
            print(f"Region: {config['region']}")
            print(f"Endpoint: {config['endpoint_config']['endpoint_id']}")
            print(f"Model: {config['endpoint_config']['model_name']}")
            print("-" * 60)
            
            # Test queries
            test_queries = [
                "What's the weather in San Francisco?",
                "What time is it in New York?",
                "Tell me about machine learning",
                "What's the weather in London and what time is it there?"
            ]
            
            for query in test_queries:
                print(f"\n🤖 Query: {query}")
                start_time = time.time()
                response = await agent.query(query)
                elapsed = (time.time() - start_time) * 1000
                print(f"📝 Response ({elapsed:.1f}ms): {response}")
                print("-" * 40)
        
        except Exception as e:
            logger.warning(f"ADK agent failed, trying direct API: {e}")
            
            # Fallback to direct API
            print("\n🔄 Falling back to Direct API Agent...")
            agent = DirectAPIAgent()
            
            print(f"Using endpoint: {agent.endpoint_config['endpoint_id']}")
            print("-" * 60)
            
            test_queries = [
                "What's the weather in San Francisco?",
                "What time is it in New York?",
                "Tell me a joke"
            ]
            
            for query in test_queries:
                print(f"\n🤖 Query: {query}")
                start_time = time.time()
                response = await agent.query(query)
                elapsed = (time.time() - start_time) * 1000
                print(f"📝 Response ({elapsed:.1f}ms): {response}")
                print("-" * 40)
                
    except Exception as e:
        logger.error(f"Error in main: {e}")
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    asyncio.run(main())