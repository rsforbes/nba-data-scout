# AI Analysis Setup

This document describes how to set up AI-powered analysis for NBA Data Scout using local LLMs via Ollama.

## Architecture

```
Windows Host (RTX 4060)
├── WSL2 (Ubuntu)
│   └── Docker Desktop
│       ├── Dev Container (nba-data-scout) ← Development environment
│       └── Ollama Container (GPU-enabled) ← LLM inference
```

## Prerequisites

### 1. NVIDIA Container Toolkit (WSL2 - One-time setup)

**Run these commands in WSL2 (NOT in the dev container):**

```bash
# Add NVIDIA Container Toolkit repository
distribution=$(. /etc/os-release;echo $ID$VERSION_ID)
curl -fsSL https://nvidia.github.io/libnvidia-container/gpgkey | sudo gpg --dearmor -o /usr/share/keyrings/nvidia-container-toolkit-keyring.gpg
curl -s -L https://nvidia.github.io/libnvidia-container/$distribution/libnvidia-container.list | \
    sed 's#deb https://#deb [signed-by=/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg] https://#g' | \
    sudo tee /etc/apt/sources.list.d/nvidia-container-toolkit.list

# Install the toolkit
sudo apt-get update
sudo apt-get install -y nvidia-container-toolkit

# Configure Docker to use NVIDIA runtime
sudo nvidia-ctk runtime configure --runtime=docker

# Restart Docker
sudo systemctl restart docker

# Verify GPU is accessible
docker run --rm --gpus all nvidia/cuda:12.2.0-base-ubuntu22.04 nvidia-smi
```

If the last command shows your GPU info, you're all set!

### 2. Install AI Dependencies (Dev Container)

```bash
# Install the optional AI dependency group
poetry install --with ai

# This installs:
# - ollama (Python client for Ollama API)
```

### 3. Rebuild Dev Container

After installing NVIDIA Container Toolkit in WSL2:

1. In VS Code: `Ctrl+Shift+P` → "Dev Containers: Rebuild Container"
2. This will start both the dev container and Ollama container
3. Wait for containers to start (~1-2 minutes first time)

### 4. Pull LLM Model

```bash
# From inside the dev container
scout-ai pull
```

This downloads the Llama 3.2 3B model (~2GB, one-time download).

## Usage

### Check Ollama Connection

```bash
scout-ai check
```

Expected output:
```
✓ Ollama is accessible
  Host: http://ollama:11434
  Model: llama3.2:3b
```

### Analyze Event Log

After running a crawl with Scout:

```bash
scout-ai analyze scout_output/events.jsonl
```

This will:
1. Categorize `__NEXT_DATA__` blocks (player data, game data, etc.)
2. Classify discovered API endpoints
3. Suggest URL filter patterns based on discoveries
4. Generate a summary with key findings and next steps
5. Output results to `scout_output/events_insights.json`

### Example Workflow

```bash
# 1. Crawl NBA.com
python examples/scout_example.py

# 2. Analyze discoveries with AI
scout-ai analyze scout_output/events.jsonl

# 3. Review insights
cat scout_output/events_insights.json
```

## Configuration

The AI analyzer can be configured in your code:

```python
from nba_data_scout.ai.analyzer import EventAnalyzer

# Use different model
analyzer = EventAnalyzer(model="llama3.1:8b")

# Use different Ollama host
analyzer = EventAnalyzer(host="http://localhost:11434")

# Adjust temperature for more creative responses
analyzer = EventAnalyzer(temperature=0.7)
```

## Supported Models

With your RTX 4060 (8GB VRAM):

| Model | VRAM | Speed | Best For |
|-------|------|-------|----------|
| llama3.2:3b (default) | ~2GB | ~70 tok/s | Fast categorization |
| llama3.1:8b | ~5GB | ~30 tok/s | Better reasoning |
| mistral:7b | ~4.5GB | ~35 tok/s | General purpose |
| phi3:mini | ~2.3GB | ~60 tok/s | Code understanding |

To use a different model:

```bash
# Pull the model
docker exec nba-scout-ollama ollama pull llama3.1:8b

# Use it in code
analyzer = EventAnalyzer(model="llama3.1:8b")
```

## Troubleshooting

### "Cannot connect to Ollama"

```bash
# Check if Ollama container is running
docker ps | grep ollama

# If not running, restart dev container
# In VS Code: Ctrl+Shift+P → "Dev Containers: Rebuild Container"
```

### "GPU not available in container"

Make sure you:
1. Installed NVIDIA Container Toolkit in WSL2 (not dev container)
2. Restarted Docker after installation (`sudo systemctl restart docker`)
3. Rebuilt the dev container

### Slow inference / No GPU acceleration

```bash
# Check GPU from Ollama container
docker exec nba-scout-ollama nvidia-smi

# Should show your RTX 4060
# If not, check NVIDIA Container Toolkit installation
```

## Cost

Running locally with Ollama is **completely free**:
- No API costs
- No rate limits
- Runs offline
- Privacy (data never leaves your machine)

## Performance

With your RTX 4060:
- Llama 3.2 3B: ~70 tokens/sec
- 1000 events analyzed in ~5 minutes
- Instant startup (model stays in VRAM)
