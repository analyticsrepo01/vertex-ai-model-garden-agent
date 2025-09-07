import asyncio
import subprocess
import json
import requests
from typing import AsyncGenerator, Dict, Any, List, Optional
from google.adk.models import BaseLlm
from google.genai.types import GenerateContentResponse, Content, Part

class CustomVertexModel(BaseLlm):
    """Custom model that directly calls the Vertex AI endpoint"""
    
    def __init__(self, endpoint_url: str, project_id: str, location: str, endpoint_id: str):
        super().__init__(model="custom_vertex_model")
        self.endpoint_url = endpoint_url
        self.project_id = project_id
        self.location = location
        self.endpoint_id = endpoint_id
        self._auth_token = None
    
    def _get_auth_token(self) -> str:
        """Get fresh authentication token"""
        try:
            token = subprocess.check_output(
                ["gcloud", "auth", "print-access-token", "-q"]
            ).decode().strip()
            return token
        except Exception as e:
            raise Exception(f"Failed to get auth token: {e}")
    
    def _call_endpoint(self, prompt: str, max_tokens: int = 1000) -> str:
        """Make direct call to Vertex AI endpoint"""
        token = self._get_auth_token()
        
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
        
        response = requests.post(self.endpoint_url, headers=headers, json=data)
        
        if response.status_code != 200:
            raise Exception(f"API call failed: {response.status_code} - {response.text}")
        
        result = response.json()
        if "predictions" in result and result["predictions"]:
            return result["predictions"][0]
        
        raise Exception("No predictions in response")
    
    async def generate_content_async(
        self,
        contents: List[Content],
        **kwargs
    ) -> AsyncGenerator[GenerateContentResponse, None]:
        """Generate content asynchronously"""
        
        # Convert contents to a single prompt string
        prompt_parts = []
        for content in contents:
            for part in content.parts:
                if hasattr(part, 'text'):
                    prompt_parts.append(part.text)
        
        prompt = "\n".join(prompt_parts)
        
        try:
            # Run the blocking call in an executor
            loop = asyncio.get_event_loop()
            response_text = await loop.run_in_executor(
                None, 
                self._call_endpoint, 
                prompt,
                kwargs.get('max_tokens', 1000)
            )
            
            # Create response in expected format
            response = GenerateContentResponse(
                candidates=[{
                    "content": {
                        "role": "assistant", 
                        "parts": [{"text": response_text}]
                    }
                }]
            )
            
            yield response
            
        except Exception as e:
            # Create error response
            error_response = GenerateContentResponse(
                candidates=[{
                    "content": {
                        "role": "assistant", 
                        "parts": [{"text": f"Error: {str(e)}"}]
                    }
                }]
            )
            yield error_response