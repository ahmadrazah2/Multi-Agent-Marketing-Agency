# 🚀 Agency AI — Multi-Agent Marketing Campaign Platform

<div align="center">

![Agent Workflow](docs/agent_workflow.png)

**An autonomous AI marketing agency** that researches your market, writes copy, designs ad creatives with real AI-generated images, and quality-checks everything — all from a single prompt.

Built with **CrewAI** • **FastAPI** • **React** • **HuggingFace FLUX** • **Local LLM (Mistral 7B)**

</div>

---

## ✨ Features

- 🔍 **Real-time Market Research** — Agent searches Google via SerpAPI for live trends, competitor data, and audience insights
- ✍️ **Platform-Specific Copywriting** — Generates tailored posts for Twitter/X, LinkedIn, and Instagram + a full blog outline
- 🎨 **AI-Generated Ad Creatives** — Produces 3 detailed image prompts, then generates actual images using HuggingFace FLUX.1-schnell
- 📋 **Brand Quality Control** — A Brand Manager agent reviews all outputs against your guidelines
- 🖥️ **Live Dashboard** — React frontend with real-time SSE streaming, accordion panels, and activity logs
- 🏠 **100% Local LLM** — Runs entirely on your machine with Mistral 7B (or swap in any cloud API)

---

## 🤖 Meet the Crew

| Agent | Role | Tools | Output |
|---|---|---|---|
| 🔍 **The Strategist** | Market Research | Google Search (SerpAPI) | Strategic Brief with trends, competitors, audience |
| ✍️ **The Copywriter** | Creative Copy | — | 3 social posts + blog outline |
| 🎨 **The Designer** | Ad Creatives | — | 3 image prompts → AI-generated images (FLUX) |
| 📋 **The Manager** | Quality Control | — | PASS / REVISION verdict + feedback |

---

## 📁 Project Structure

```
market_agent/
├── app.py                  # FastAPI backend + SSE streaming + image generation
├── agents.py               # CrewAI agent definitions
├── tasks.py                # Task definitions with JSON schema prompts
├── tools.py                # SerpAPI Google Search tool
├── main.py                 # CLI entry point (alternative to web UI)
├── start_server.sh         # Local Mistral 7B model server launcher
├── requirements.txt        # Python dependencies
├── .env                    # API keys (never commit!)
├── generated_images/       # AI-generated ad creative images
├── frontend/
│   ├── src/
│   │   └── App.jsx         # React frontend with live dashboard
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
├── secure_gateway.py       # Optional: Secure API gateway
├── run_secure_gateway.sh   # Optional: Gateway launcher
└── docs/
    └── agent_workflow.png  # Architecture diagram
```

---

## ⚙️ Setup

### Prerequisites

- **Python 3.10+**
- **Node.js 18+** (for the React frontend)
- **~5GB disk space** (if using local Mistral 7B model)

### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/market_agent.git
cd market_agent
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
source venv/bin/activate   # On Windows: venv\Scripts\activate
```

### 3. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure API Keys

```bash
cp .env.example .env
```

Edit `.env` with your keys:

```env
# Required: For real-time Google Search (Strategist agent)
SERPAPI_API_KEY=your_serpapi_key_here

# Optional: Only if using Groq cloud API instead of local model
GROQ_API_KEY=your_groq_key_here
```

> - 🔑 **SerpAPI Key**: Get one at [serpapi.com](https://serpapi.com/manage-api-key) (100 free searches/month)
> - 🔑 **Groq API Key** (optional): Get one free at [console.groq.com](https://console.groq.com/keys)

### 5. Install Frontend Dependencies

```bash
cd frontend
npm install
cd ..
```

---

## 🧠 Choosing Your LLM

This project supports **three LLM configurations**. Choose the one that fits your setup:

### Option A: Local Mistral 7B (Default — Free, Private, Offline)

This runs a Mistral 7B model entirely on your machine using `llama-cpp-python`.

**Step 1:** Download the model

```bash
mkdir -p mistral_models/7B-Instruct-v0.3-GGUF
# Download from HuggingFace:
# https://huggingface.co/TheBloke/Mistral-7B-Instruct-v0.3-GGUF
# Place the .gguf file in the folder above
```

**Step 2:** Start the model server

```bash
bash start_server.sh
```

This starts an OpenAI-compatible API at `http://localhost:8000/v1`.

**Step 3:** No changes needed in `app.py` — it's already configured for local:

```python
LOCAL_MODEL_SERVER = "http://localhost:8000/v1"
LOCAL_MODEL_NAME   = "openai/mistral-7b-local"
```

---

### Option B: Groq Cloud API (Fast, Free Tier Available)

If you don't want to run a local model, use Groq's ultra-fast cloud inference.

**Step 1:** Get your API key at [console.groq.com](https://console.groq.com/keys)

**Step 2:** Add to `.env`:

```env
GROQ_API_KEY=your_groq_api_key_here
```

**Step 3:** Update `app.py` — change the LLM configuration:

```python
# Replace these lines:
LOCAL_MODEL_SERVER = "http://localhost:8000/v1"
LOCAL_MODEL_NAME   = "openai/mistral-7b-local"

# With:
LOCAL_MODEL_SERVER = "https://api.groq.com/openai/v1"
LOCAL_MODEL_NAME   = "groq/llama-3.3-70b-versatile"
```

**Step 4:** Update the LLM initialization in `run_crew_campaign()`:

```python
llm = LLM(
    model="groq/llama-3.3-70b-versatile",
    api_key=os.getenv("GROQ_API_KEY"),
    temperature=0.7,
    max_tokens=2048,
)
```

> ⚡ **Groq** is extremely fast (~300 tokens/second) and has a generous free tier.

---

### Option C: OpenAI API

**Step 1:** Get your API key at [platform.openai.com](https://platform.openai.com/api-keys)

**Step 2:** Add to `.env`:

```env
OPENAI_API_KEY=your_openai_api_key_here
```

**Step 3:** Update `app.py`:

```python
llm = LLM(
    model="gpt-4o-mini",
    api_key=os.getenv("OPENAI_API_KEY"),
    temperature=0.7,
    max_tokens=2048,
)
```

---

## 🎨 HuggingFace Image Generation

The Designer agent's prompts are automatically turned into real images using **FLUX.1-schnell** via the HuggingFace Inference API.

### Setup

1. Get a free HuggingFace token at [huggingface.co/settings/tokens](https://huggingface.co/settings/tokens)
2. Update the token in `app.py`:

```python
HF_TOKEN = "hf_your_token_here"
```

> 💡 The free tier supports ~1000 image generations/month. Each campaign generates 3 images.

---

## 🚀 Running the Application

### Terminal 1: Start the Local Model Server (if using Option A)

```bash
bash start_server.sh
```

### Terminal 2: Start the FastAPI Backend

```bash
uvicorn app:app --port 8001 --reload
```

### Terminal 3: Start the React Frontend

```bash
cd frontend
npm run dev
```

### Open the Dashboard

Navigate to **http://localhost:5173** in your browser.

1. Enter your **Product Name** (e.g., "EcoBottle Pro")
2. Enter your **Brand Guidelines** (e.g., "Sustainable, minimalist, eco-friendly. Colors: forest green and cream.")
3. Click **Launch Campaign** 🚀
4. Watch the agents work in real-time!

---

## 🔄 How It Works

```
[User Input: Product Name + Brand Guidelines]
                    │
                    ▼
    🔍 Strategist searches Google in real-time
                    │ Strategic Brief (JSON)
                    ▼
    ✍️ Copywriter writes social posts + blog outline
                    │ Marketing Copy (JSON)
                    ▼
    🎨 Designer generates 3 ad creative prompts
                    │ Ad Prompts (JSON)
                    ▼
    🖼️ FLUX.1-schnell generates actual images
                    │ 3 AI-Generated Images
                    ▼
    📋 Manager reviews all outputs
                    │ PASS ✅ or REVISION ⚠️
                    ▼
    [Campaign Dashboard with all results]
```

---

## 🖥️ Frontend Dashboard (React + Vite)

The platform includes a modern, responsive React web interface styling with Tailwind CSS and Lucide React icons.

- **Real-time Server-Sent Events (SSE)**: Streams live status updates, tool execution traces, and agent outputs seamlessly.
- **Dynamic Content Rendering**: Complex JSON structures and nested arrays produced by the LLM are recursively parsed and displayed in elegant accordion cards.
- **Markdown & Image Support**: Outputs are rendered using `react-markdown` for perfect formatting, and AI-generated ad creatives load dynamically with active loading states.
- **Defensive Parsing**: Hardened JSON parsers ensure the UI never crashes, even if the local LLM generates malformed JSON.

---

## 🛠️ Tech Stack

| Technology | Purpose |
|---|---|
| [CrewAI](https://github.com/joaomdmoura/crewAI) | Multi-agent orchestration |
| [FastAPI](https://fastapi.tiangolo.com/) | Backend API with SSE streaming |
| [React](https://react.dev/) + [Vite](https://vite.dev/) | Frontend dashboard |
| [Tailwind CSS](https://tailwindcss.com/) | UI styling |
| [HuggingFace FLUX.1](https://huggingface.co/black-forest-labs/FLUX.1-schnell) | AI image generation |
| [Mistral 7B](https://huggingface.co/TheBloke/Mistral-7B-Instruct-v0.3-GGUF) | Local LLM (default) |
| [Groq](https://groq.com/) / [OpenAI](https://openai.com/) | Cloud LLM alternatives |
| [SerpAPI](https://serpapi.com/) | Real-time Google Search |
| [llama-cpp-python](https://github.com/abetlen/llama-cpp-python) | Local model server |

---

## 📝 Example Output

After running with `GlowStep: Smart Stair Safety Lights`:

| Agent | Output |
|---|---|
| 🔍 Strategist | Market trends, competitor analysis, target audience profiles, recommended channels |
| ✍️ Copywriter | Twitter/X post (280 chars), LinkedIn article, Instagram caption with hashtags, blog outline |
| 🎨 Designer | 3 AI-generated ad images with prompts for different platforms |
| 📋 Manager | ✅ PASS — detailed feedback on each piece with brand alignment notes |

---

## 🔐 Optional: Secure API Gateway

For production deployments, use the included secure gateway:

```bash
# Start model server
bash start_server.sh

# Start secure gateway on port 8080
bash run_secure_gateway.sh
```

Features: API key authentication, rate limiting, input/output size limits.

See `secure_gateway.py` and `deploy/nginx-secure-gateway.conf` for details.

---

## 📜 License

This project is open source and available under the [MIT License](LICENSE).

---

## 🤝 Contributing

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

<div align="center">

**Built with ❤️ by Ahmad**

</div>
