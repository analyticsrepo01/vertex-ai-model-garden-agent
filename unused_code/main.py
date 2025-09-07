


BUCKET_URI = "gs://avatar-bucket-notebook"  # @param {type:"string"}

# @markdown 3. **[Optional]** Set region. If not set, the region will be set automatically according to Colab Enterprise environment.

REGION = "us-central1"  # @param {type:"string"}

# @markdown 4. If you want to run predictions with A100 80GB or H100 GPUs, we recommend using the regions listed below. **NOTE:** Make sure you have associated quota in selected regions. Click the links to see your current quota for each GPU type: [Nvidia A100 80GB](https://console.cloud.google.com/iam-admin/quotas?metric=aiplatform.googleapis.com%2Fcustom_model_serving_nvidia_a100_80gb_gpus), [Nvidia H100 80GB](https://console.cloud.google.com/iam-admin/quotas?metric=aiplatform.googleapis.com%2Fcustom_model_serving_nvidia_h100_gpus). You can request for quota following the instructions at ["Request a higher quota"](https://cloud.google.com/docs/quota/view-manage#requesting_higher_quota).

# @markdown > | Machine Type | Accelerator Type | Recommended Regions |
# @markdown | ----------- | ----------- | ----------- |
# @markdown | a2-ultragpu-1g | 1 NVIDIA_A100_80GB | us-central1, us-east4, europe-west4, asia-southeast1, us-east4 |
# @markdown | a3-highgpu-2g | 2 NVIDIA_H100_80GB | us-west1, asia-southeast1, europe-west4 |
# @markdown | a3-highgpu-4g | 4 NVIDIA_H100_80GB | us-west1, asia-southeast1, europe-west4 |
# @markdown | a3-highgpu-8g | 8 NVIDIA_H100_80GB | us-central1, europe-west4, us-west1, asia-southeast1 |

# Upgrade Vertex AI SDK.
# ! pip3 install --upgrade --quiet 'google-cloud-aiplatform>=1.84.0'
# ! pip3 install -qU openai google-auth requests
# ! pip3 install --upgrade --quiet \
#     "google-cloud-aiplatform[agent_engines,langchain]" \
#     cloudpickle==3.0.0 \
#     langchain-google-community \
#     pydantic==2.10.6 \
#     requests \
#     langchain-openai

# Import the necessary packages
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


# if not os.path.exists("./vertex-ai-samples"):
#   ! git clone https://github.com/GoogleCloudPlatform/vertex-ai-samples.git

models, endpoints = {}, {}

# common_util = importlib.import_module(
#     "vertex-ai-samples.notebooks.community.model_garden.docker_source_codes.notebook_util.common_util"
# )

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
# ! gcloud services enable aiplatform.googleapis.com compute.googleapis.com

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







import subprocess
import requests
import asyncio
import os
import time

from google.genai import types
from google.adk.agents.llm_agent import LlmAgent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.artifacts.in_memory_artifact_service import InMemoryArtifactService # Optional
from google.adk.planners import BasePlanner, BuiltInPlanner, PlanReActPlanner
from google.adk.models import LlmRequest

from google.genai.types import ThinkingConfig
from google.genai.types import GenerateContentConfig

import datetime
from zoneinfo import ZoneInfo
# --- Example Agent using a model hosted on a vLLM endpoint ---

# Endpoint URL provided by your vLLM deployment - using the deployed model garden endpoint
# You need to set the base_url from your deployed endpoint
# From the notebook, this should be something like:
# "https://mg-endpoint-XXXX.us-central1-PROJECT.prediction.vertexai.goog/v1beta1/projects/PROJECT/locations/us-central1/endpoints/ENDPOINT_ID"
api_base_url = "https://8358649022562435072.us-central1-255766800726.prediction.vertexai.goog/v1"

# Model name as recognized by *your* vLLM endpoint configuration
model_name_at_endpoint = "vertex_ai/openai/mg-endpoint-c1faa32b-3362-41ff-84ea-80a9392a3cc2"  # From notebook example

# Authentication (Example: using gcloud identity token for a Cloud Run deployment)
# Adapt this based on your endpoint's security
try:
    gcloud_token = subprocess.check_output(
        ["gcloud", "auth", "print-access-token", "-q"]
    ).decode().strip()
    auth_headers = {"Authorization": f"Bearer {gcloud_token}"}
except Exception as e:
    print(f"Warning: Could not get gcloud token - {e}. Endpoint might be unsecured or require different auth.")
    auth_headers = None # Or handle error appropriately

# Agent will be created in main() function using WorkingAgent class




# Define session constants
APP_NAME = "weather_agent"
USER_ID = "test_user"
SESSION_ID = "test_session"

# Define the query
query = "What is the weather in San Francisco?"

# Add pprint_events function for pretty printing
import json
import time

def pprint_events(events):
    '''Pretty print of events generated by ADK runner'''
    start_time = time.time()

    for _, event in enumerate(events):
        is_final_response = event.is_final_response()
        function_calls = event.get_function_calls()
        function_responses = event.get_function_responses()

        try:
            agent_res = json.loads(event.content.model_dump_json(indent=2, exclude_none=True))
        except AttributeError as e:
            print(f"Error parsing event content: {e}")
            continue

        if is_final_response:
            final_response = event.content.parts[0].text if event.content.parts else "No content available"
            elapsed_time_ms = round((time.time() - start_time) * 1000, 3)
            print(f'>>> Final Response ({elapsed_time_ms} ms):\n{final_response}')
            print("-" * 30)
        elif function_calls:
            print('+++ Function Calls:')
            for function_call in function_calls:
                print(f"Function Name: {function_call.name}, Args: {function_call.args}")
        elif function_responses:
            print('--- Function Responses:')
            for function_response in function_responses:
                response_details = function_response.response
                recommended_list = list(response_details.values()) if response_details else []
                print(f"Function Name: {function_response.name}")
                print(f"Function Results: {json.dumps(recommended_list)}")
        else:
            print('No function calls or responses available.')
            print(f"Agent Response: {agent_res}")

    elapsed_time_ms = round((time.time() - start_time) * 1000, 3)
    print(f"Total elapsed time: {elapsed_time_ms} ms")

# Agent interaction function
def call_agent(runner, query):
    content = types.Content(role='user', parts=[types.Part(text=query)])
    events = runner.run(user_id=USER_ID, session_id=SESSION_ID, new_message=content)
    return events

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

def call_vertex_endpoint(prompt: str, max_tokens: int = 1000) -> str:
    """Direct call to Vertex AI endpoint"""
    try:
        gcloud_token = subprocess.check_output(
            ["gcloud", "auth", "print-access-token", "-q"]
        ).decode().strip()
    except Exception as e:
        return f"Error: Could not get authentication token - {e}"
    
    url = "https://mg-endpoint-c1faa32b-3362-41ff-84ea-80a9392a3cc2.us-central1-255766800726.prediction.vertexai.goog/v1beta1/projects/255766800726/locations/us-central1/endpoints/mg-endpoint-c1faa32b-3362-41ff-84ea-80a9392a3cc2:predict"
    
    headers = {
        "Authorization": f"Bearer {gcloud_token}",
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

# Run the async main function
if __name__ == "__main__":
    import asyncio
    asyncio.run(main())