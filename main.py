"""
main.py
-------
Entry point for the Multi-Agent Marketing Agency powered by CrewAI + Local Mistral 7B + SerpAPI.

SETUP (two steps):
  1. Start the local model server in a separate terminal:
       bash start_server.sh
  2. Then run the agents:
       python main.py

Only SERPAPI_API_KEY is required in .env (GROQ_API_KEY no longer needed).
"""

import os
import sys
import urllib.request
from dotenv import load_dotenv
from crewai import Crew, Process, LLM

from agents import create_agents
from tasks import create_tasks

# Load environment variables from .env
load_dotenv()

# ─── Configuration ───────────────────────────────────────────
LOCAL_MODEL_SERVER = "http://localhost:8000/v1"
LOCAL_MODEL_NAME   = "openai/mistral-7b-local"   # "openai/" prefix = OpenAI-compat endpoint


def check_server_running(base_url: str) -> bool:
    """Return True if the local llama.cpp server is reachable."""
    try:
        urllib.request.urlopen(f"{base_url}/models", timeout=3)
        return True
    except Exception:
        return False


def main():
    # ──────────────────────────────────────────────────────────
    # 1. Validate environment
    # ──────────────────────────────────────────────────────────
    serpapi_key = os.getenv("SERPAPI_API_KEY")
    if not serpapi_key:
        raise EnvironmentError("❌ SERPAPI_API_KEY is missing. Add it to your .env file.")

    # ──────────────────────────────────────────────────────────
    # 2. Check local model server
    # ──────────────────────────────────────────────────────────
    print("\n" + "=" * 60)
    print("🚀  MULTI-AGENT MARKETING AGENCY")
    print("    Powered by CrewAI  ·  Mistral 7B (local)  ·  SerpAPI")
    print("=" * 60 + "\n")

    print("🔍 Checking local model server...", end=" ", flush=True)
    if not check_server_running(LOCAL_MODEL_SERVER):
        print("❌ NOT RUNNING\n")
        print("⚠️  Please start the local model server first:")
        print("    → Open a NEW terminal tab and run:")
        print("        bash start_server.sh")
        print("\n    Wait for it to print 'Application startup complete.'")
        print("    Then re-run:  python main.py\n")
        sys.exit(1)
    print("✅ Online\n")

    # ──────────────────────────────────────────────────────────
    # 3. Get User Inputs
    # ──────────────────────────────────────────────────────────
    product_name = input("📦 Enter the product name to launch: ").strip()
    if not product_name:
        product_name = "SmartWidget Pro"

    brand_guidelines = input(
        "🎨 Enter your brand guidelines (tone, values, style, colors, etc.):\n> "
    ).strip()
    if not brand_guidelines:
        brand_guidelines = (
            "Modern, innovative, and approachable. Use clear and confident language. "
            "Colors: deep blue and white. Target: tech-savvy professionals aged 25-45."
        )

    print(f"\n✅ Product     : {product_name}")
    print(f"✅ Guidelines  : {brand_guidelines}")
    print("\n⚙️  Assembling your marketing crew...\n")

    # ──────────────────────────────────────────────────────────
    # 4. Initialize Local LLM
    #    "openai/" prefix tells litellm to use OpenAI-compatible
    #    protocol; base_url routes it to our local llama.cpp server.
    # ──────────────────────────────────────────────────────────
    llm = LLM(
        model=LOCAL_MODEL_NAME,
        base_url=LOCAL_MODEL_SERVER,
        api_key="not-required",   # local server doesn't need a real key
        temperature=0.7,
        max_tokens=2048,
    )

    # ──────────────────────────────────────────────────────────
    # 5. Create Agents & Tasks
    # ──────────────────────────────────────────────────────────
    agents = create_agents(llm=llm, brand_guidelines=brand_guidelines)
    tasks = create_tasks(
        agents=agents,
        product_name=product_name,
        brand_guidelines=brand_guidelines,
    )

    # ──────────────────────────────────────────────────────────
    # 6. Assemble the Crew
    # ──────────────────────────────────────────────────────────
    marketing_crew = Crew(
        agents=list(agents.values()),
        tasks=tasks,
        process=Process.sequential,   # Research → Copy → Design → Review
        verbose=True,
    )

    # ──────────────────────────────────────────────────────────
    # 7. Launch!
    # ──────────────────────────────────────────────────────────
    print("=" * 60)
    print(f"🎯 Launching campaign for: {product_name}")
    print("=" * 60 + "\n")

    result = marketing_crew.kickoff()

    # ──────────────────────────────────────────────────────────
    # 8. Display Final Output
    # ──────────────────────────────────────────────────────────
    print("\n" + "=" * 60)
    print("🏁  CAMPAIGN COMPLETE – MANAGER'S FINAL REVIEW")
    print("=" * 60)
    print(result)
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
