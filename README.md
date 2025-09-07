# Vertex AI Model Garden Agent Integration

**Created by:** Saurabh  
**License:** MIT  
**Version:** 1.0.0

This repository demonstrates how to build AI agents using deployed Vertex AI Model Garden endpoints with automatic endpoint discovery and Google Agent Development Kit (ADK) integration.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Google Cloud](https://img.shields.io/badge/Google%20Cloud-Vertex%20AI-blue.svg)](https://cloud.google.com/vertex-ai)

## 📋 Overview

This project provides:
- **Automatic endpoint discovery** - No hardcoded project IDs or endpoint URLs
- **Model Garden integration** - Works with any deployed Model Garden LLM
- **Agent Development Kit (ADK)** - Full agent capabilities with tools and functions
- **Direct API fallback** - Simple API calls when ADK isn't available
- **Production-ready patterns** - Authentication, error handling, and logging

## 🏗️ Architecture

```mermaid
graph TB
    A[User Query] --> B[AutoAgent]
    B --> C[EndpointDiscovery]
    C --> D[List Endpoints]
    C --> E[Get Latest MG Endpoint]
    E --> F[Generate Config]
    F --> G[Create LiteLLM Model]
    G --> H[ADK Agent with Tools]
    H --> I[Weather Tool]
    H --> J[Time Tool]
    H --> K[Response]
    
    B --> L[DirectAPIAgent - Fallback]
    L --> M[Direct Vertex API Call]
    M --> K
```

## 🚀 Quick Start

### Prerequisites

1. **Google Cloud Project** with Vertex AI enabled
2. **Deployed Model Garden endpoint** (see deployment section)
3. **Authentication** configured (`gcloud auth login`)

### Installation

```bash
# Install required packages
pip install -r requirements.txt

# Or install individually
pip install google-cloud-aiplatform[agent_engines,langchain]
pip install google-adk
pip install litellm
pip install openai
pip install requests
```

### Basic Usage

```python
from main import AutoAgent
import asyncio

async def main():
    # Initialize agent with automatic endpoint discovery
    agent = AutoAgent()
    
    # Query the agent
    response = agent.query("What's the weather in San Francisco?")
    print(response)

asyncio.run(main())
```

### Command Line Usage

```bash
# Discover endpoints and show configuration
python endpoint_discovery.py

# Run the automatic agent
python main.py
```

**Example Output:**
```
🔍 Initializing Automatic Agent with Endpoint Discovery...
============================================================
Project: my-project-0004-346516 (255766800726)
Region: us-central1
Endpoint: mg-endpoint-40029dbd-c811-4ed3-b397-5118e8e451c3
Model: vertex_ai/openai/mg-endpoint-40029dbd-c811-4ed3-b397-5118e8e451c3
------------------------------------------------------------

🤖 Query: What's the weather in San Francisco?
📝 Response (1247.3ms): Based on the weather information I retrieved, it's currently 70 degrees and foggy in San Francisco.
```

## 📁 File Structure

```
vertex-ai-model-garden-agent/
├── README.md                              # This file
├── LICENSE                                # MIT License
├── requirements.txt                       # Python dependencies
├── endpoint_discovery.py                  # Automatic endpoint discovery
├── main.py                               # Main automatic agent
├── model_garden_integration_with_agent.ipynb  # Jupyter notebook tutorial
├── unused_code/                          # Legacy/experimental code
│   ├── README.md                         # Documentation for unused files
│   ├── main.py                          # Original hardcoded version
│   └── *.py                             # Other legacy files
└── examples/                             # Usage examples (coming soon)
    ├── basic_agent.py                    # Simple agent example
    ├── advanced_tools.py                 # Custom tools example
    └── batch_processing.py               # Batch queries example
```

## 🔍 Endpoint Discovery

The `EndpointDiscovery` class automatically finds and configures Model Garden endpoints:

```python
from endpoint_discovery import EndpointDiscovery

# Initialize discovery
discovery = EndpointDiscovery()

# List all Model Garden endpoints
endpoints = discovery.list_endpoints(filter_model_garden=True)

# Get the latest endpoint
latest = discovery.get_latest_model_garden_endpoint()

# Generate configuration
config = discovery.generate_model_config(latest)
print(f"Endpoint ID: {config['endpoint_id']}")
print(f"Base URL: {config['base_url']}")
```

**Real Output Example:**
```
Project ID: my-project-0004-346516
Project Number: 255766800726
Region: us-central1
--------------------------------------------------
Model Garden Endpoints:
1. google-gemma3-gemma-3-27b-it-1757055136
   ID: mg-endpoint-40029dbd-c811-4ed3-b397-5118e8e451c3
   Created: 2025-09-05 06:52:22.514112+00:00
   Status: ✓ Healthy

CONFIGURATION FOR LATEST ENDPOINT:
ENDPOINT_ID: mg-endpoint-40029dbd-c811-4ed3-b397-5118e8e451c3
PROJECT_ID: my-project-0004-346516
PROJECT_NUMBER: 255766800726
REGION: us-central1
MODEL_NAME: vertex_ai/openai/mg-endpoint-40029dbd-c811-4ed3-b397-5118e8e451c3
```

### Environment Variables

The discovery script can set these environment variables:

```bash
export VERTEX_PROJECT_ID='your-project-id'
export VERTEX_PROJECT_NUMBER='123456789'
export VERTEX_REGION='us-central1'
export VERTEX_ENDPOINT_ID='mg-endpoint-xyz'
export VERTEX_MODEL_NAME='vertex_ai/openai/mg-endpoint-xyz'
export VERTEX_BASE_URL='https://...'
```

## 🤖 Agent Types

### 1. AutoAgent (Recommended)

Full-featured agent using ADK with automatic endpoint discovery:

```python
from main import AutoAgent
import asyncio

async def main():
    agent = AutoAgent()
    response = await agent.query("What's the weather in New York?")
    print(response)

asyncio.run(main())
```

**Features:**
- Automatic endpoint discovery
- Tool/function calling
- Conversation memory
- Error handling
- Authentication management

### 2. DirectAPIAgent (Fallback)

Simple agent using direct API calls:

```python
from main import DirectAPIAgent

agent = DirectAPIAgent()
response = agent.query("Tell me about machine learning")
```

**Features:**
- Direct Vertex AI API calls
- Simple tool integration
- Lightweight
- Fast responses

## 🛠️ Available Tools

### Weather Tool
```python
def get_weather(city: str) -> str:
    """Get simulated weather information for a city."""
```

### Time Tool
```python
def get_current_time(city: str) -> str:
    """Get current time for a specific city."""
```

### Adding Custom Tools

```python
from google.adk.tools import FunctionTool

def my_custom_tool(param: str) -> str:
    """Your custom tool function."""
    return f"Processed: {param}"

# Add to agent
agent.tools.append(FunctionTool(func=my_custom_tool))
```

## 🚀 Model Garden Deployment

### Supported Models

- **Qwen3-32B** - Advanced reasoning and tool calling
- **Llama 4 Scout** - Latest Meta model with function calling
- **Llama 3.3-70B** - Instruction-tuned model
- **DeepSeek-R1** - Research-focused model
- **Gemma 3-27B** - Google's efficient model

### Deployment Example

```python
from vertexai.preview import model_garden

# Deploy Qwen3 with tool calling enabled
model = model_garden.OpenModel("publishers/qwen/models/qwen3@qwen3-32b")
container_spec = model.list_deploy_options()[0].container_spec

# Enable tool calling for Qwen3
container_spec.args.extend([
    "--tool-call-parser=qwen25",
    "--enable-auto-tool-choice"
])

# Deploy
endpoint = model.deploy(
    serving_container_spec=container_spec,
    machine_type="g2-standard-48",
    accelerator_type="NVIDIA_L4",
    accelerator_count=4
)
```

### Deployment Commands

```bash
# For vLLM-based models (Qwen3, Gemma)
--tool-call-parser=qwen25
--enable-auto-tool-choice

# For SGLang-based models (Llama 4)
--tool-call-parser=pythonic
```

## 🔧 Configuration

### Authentication

```bash
# Login to Google Cloud
gcloud auth login

# Set project (optional, auto-detected)
gcloud config set project YOUR_PROJECT_ID

# Application default credentials
gcloud auth application-default login
```

### Region Configuration

```python
# Automatic region detection
agent = AutoAgent()

# Manual region override
agent = AutoAgent(region="us-west1")
```

### Model Configuration

```python
# Custom model parameters
agent = AutoAgent()
agent.agent.model.temperature = 0.7
agent.agent.model.max_tokens = 1000
```

## 📊 Usage Examples

### Basic Q&A

```python
agent = AutoAgent()

# Simple question
response = agent.query("What is machine learning?")

# Weather query (uses tools)
response = agent.query("What's the weather in London?")

# Time query (uses tools)
response = agent.query("What time is it in Tokyo?")
```

### Batch Processing

```python
async def process_queries(queries):
    agent = AutoAgent()
    results = []
    
    for query in queries:
        response = agent.query(query)
        results.append({"query": query, "response": response})
    
    return results

queries = [
    "What's the weather in San Francisco?",
    "What time is it in New York?",
    "Explain quantum computing"
]

results = await process_queries(queries)
```

### Error Handling

```python
try:
    agent = AutoAgent()
    response = agent.query("Your question here")
except RuntimeError as e:
    print(f"No endpoints found: {e}")
except Exception as e:
    print(f"Unexpected error: {e}")
```

## 🔍 Debugging

### Endpoint Information

```python
from endpoint_discovery import EndpointDiscovery

discovery = EndpointDiscovery()

# List all endpoints
endpoints = discovery.list_endpoints(filter_model_garden=False)
for ep in endpoints:
    print(f"Name: {ep['name']}")
    print(f"ID: {ep['endpoint_id']}")
    print(f"Created: {ep['create_time']}")
    print(f"Healthy: {discovery.test_endpoint_connectivity(ep)}")
```

### Logging

```python
import logging

# Enable debug logging
logging.basicConfig(level=logging.DEBUG)

# Agent with debug info
agent = AutoAgent()
config = agent.get_config_info()
print(json.dumps(config, indent=2))
```

### Tool Debugging

```python
# Monitor tool calls
response = agent.query("What's the weather in SF?")

# Check logs for tool activity
# [DEBUG] Tool activity: Called get_weather with args: {'city': 'San Francisco'}
```

## 🚦 Testing

### Unit Tests

```python
# Test endpoint discovery
discovery = EndpointDiscovery()
assert discovery.project_id is not None
assert discovery.region is not None

# Test agent creation
agent = AutoAgent()
assert agent.endpoint_config is not None
```

### Integration Tests

```python
# Test full workflow
agent = AutoAgent()
response = agent.query("Hello, how are you?")
assert isinstance(response, str)
assert len(response) > 0
```

### Performance Testing

```python
import time

agent = AutoAgent()
start_time = time.time()
response = agent.query("Quick test")
elapsed = time.time() - start_time

print(f"Response time: {elapsed:.2f}s")
```

## 🐛 Troubleshooting

### Common Issues

1. **No endpoints found**
   ```
   RuntimeError: No Model Garden endpoints found
   ```
   **Solution:** Deploy a Model Garden model first

2. **Authentication failed**
   ```
   Error: Could not get authentication token
   ```
   **Solution:** Run `gcloud auth login`

3. **Permission denied**
   ```
   403 Forbidden
   ```
   **Solution:** Check IAM roles: `roles/aiplatform.user`

4. **Tool calling not working**
   ```
   Agent doesn't use tools
   ```
   **Solution:** Ensure model was deployed with tool calling enabled

### Debug Commands

```bash
# Check authentication
gcloud auth list

# Check project configuration
gcloud config list

# List endpoints
gcloud ai endpoints list --region=us-central1

# Test endpoint
gcloud ai endpoints predict ENDPOINT_ID \
  --region=us-central1 \
  --json-request=test.json
```

## 📚 Additional Resources

- [Vertex AI Model Garden Documentation](https://cloud.google.com/vertex-ai/docs/model-garden)
- [Google Agent Development Kit](https://github.com/google/adk-python)
- [LiteLLM Documentation](https://docs.litellm.ai/)
- [Vertex AI Endpoints](https://cloud.google.com/vertex-ai/docs/predictions/overview)

## 🚀 GitHub Setup

### Cloning the Repository

```bash
git clone https://github.com/saurabh/vertex-ai-model-garden-agent.git
cd vertex-ai-model-garden-agent
```

### Setting up for Development

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up Google Cloud authentication
gcloud auth login
gcloud auth application-default login
```

### Running Tests

```bash
# Test endpoint discovery
python endpoint_discovery.py

# Test agent functionality  
python main.py

# Check configuration
python -c "from endpoint_discovery import EndpointDiscovery; d = EndpointDiscovery(); print(f'Project: {d.project_id}, Region: {d.region}')"
```

**Expected Output:**
```
# From endpoint_discovery.py
Project ID: my-project-0004-346516
Project Number: 255766800726  
Region: us-central1
Model Garden Endpoints:
1. google-gemma3-gemma-3-27b-it-1757055136
   ID: mg-endpoint-40029dbd-c811-4ed3-b397-5118e8e451c3
   Status: ✓ Healthy

# From main.py  
🤖 Query: What's the weather in San Francisco?
📝 Response (1247.3ms): Based on the weather information I retrieved, it's currently 70 degrees and foggy in San Francisco.
```

## 🤝 Contributing

We welcome contributions! Here's how to get started:

1. **Fork the repository** on GitHub
2. **Clone your fork** locally
3. **Create a feature branch** (`git checkout -b feature/amazing-feature`)
4. **Make your changes** and test thoroughly
5. **Add tests** for new functionality
6. **Update documentation** if needed
7. **Commit your changes** (`git commit -m 'Add amazing feature'`)
8. **Push to the branch** (`git push origin feature/amazing-feature`)
9. **Open a Pull Request**

### Contribution Guidelines

- Follow existing code style and conventions
- Add docstrings to all functions and classes
- Include error handling and logging
- Update the README if adding new features
- Test with multiple Model Garden endpoints if possible

### Development Setup

```bash
# Install development dependencies
pip install -r requirements.txt
pip install pytest black flake8

# Run code formatting
black *.py

# Run linting
flake8 *.py

# Run tests
pytest tests/ (when implemented)
```

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

### MIT License Summary

- ✅ Commercial use
- ✅ Modification
- ✅ Distribution
- ✅ Private use
- ❌ Liability
- ❌ Warranty

## 🆘 Support

For help and support:

### GitHub Issues
- 🐛 [Report bugs](https://github.com/saurabh/vertex-ai-model-garden-agent/issues/new?labels=bug)
- 💡 [Request features](https://github.com/saurabh/vertex-ai-model-garden-agent/issues/new?labels=enhancement)
- 📚 [Ask questions](https://github.com/saurabh/vertex-ai-model-garden-agent/discussions)

### Before Opening an Issue
1. Check the [troubleshooting section](#-troubleshooting)
2. Review the [Jupyter notebook examples](model_garden_integration_with_agent.ipynb)
3. Search existing issues
4. Include:
   - Python version (`python --version`)
   - Package versions (`pip list | grep google`)
   - Error logs and stack traces
   - Steps to reproduce

### Community
- ⭐ Star this repository if it helps you!
- 🐦 Share on social media
- 📝 Write blog posts about your experience

---

**Built with ❤️ by Saurabh using Vertex AI Model Garden and Google ADK**

*If this project helps you, please consider giving it a star ⭐*