#!/bin/bash
# ─────────────────────────────────────────────────────────────
# start_server.sh
# Starts a local OpenAI-compatible API server using the
# Mistral 7B GGUF model via llama-cpp-python.
#
# Run this FIRST in a separate terminal tab, then run main.py.
# ─────────────────────────────────────────────────────────────

MODEL_PATH="$(dirname "$0")/mistral_models/7B-Instruct-v0.3-GGUF/Mistral-7B-Instruct-v0.3.Q6_K.gguf"

echo "=================================================="
echo "  🧠 Starting Local Mistral 7B Model Server"
echo "  Model : $MODEL_PATH"
echo "  URL   : http://localhost:8000/v1"
echo "=================================================="
echo ""

# Metal GPU acceleration is used automatically on Apple Silicon.
# Adjust --n_gpu_layers based on your VRAM (use 0 for CPU-only).
python -m llama_cpp.server \
    --model "$MODEL_PATH" \
    --host 0.0.0.0 \
    --port 8000 \
    --n_ctx 4096 \
    --n_gpu_layers 32 \
    --chat_format mistral-instruct
