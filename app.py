"""
app.py
------
FastAPI backend for the Multi-Agent Marketing Agency.
Provides an endpoint to run a campaign and streams progress using SSE.
Generates ad creative images using HuggingFace FLUX.1-schnell.
"""

import os
import asyncio
import queue
import uuid
from pathlib import Path
from typing import AsyncGenerator
from concurrent.futures import ThreadPoolExecutor

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse
from dotenv import load_dotenv

from crewai import Crew, Process, LLM
from agents import create_agents
from tasks import create_tasks

# Load environment variables
load_dotenv()

app = FastAPI(title="Marketing Agency AI Platform")

# Allow requests from our React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust this in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Static Files for Generated Images ───────────────────────
IMAGES_DIR = Path("generated_images")
IMAGES_DIR.mkdir(exist_ok=True)
app.mount("/images", StaticFiles(directory=str(IMAGES_DIR)), name="images")

# ─── Configuration ───────────────────────────────────────────
LOCAL_MODEL_SERVER = "http://localhost:8000/v1"
LOCAL_MODEL_NAME   = "openai/mistral-7b-local"

# HuggingFace Image Generation
HF_TOKEN = os.getenv("HF_TOKEN")


class CampaignRequest(BaseModel):
    product_name: str
    brand_guidelines: str


def generate_ad_images(ad_creatives: list, status_queue: queue.Queue):
    """
    Generate images for ad creatives using HuggingFace FLUX.1-schnell.
    Emits image_generated events for each successfully generated image.
    """
    from huggingface_hub import InferenceClient
    
    try:
        client = InferenceClient(api_key=HF_TOKEN)
        
        for i, creative in enumerate(ad_creatives):
            try:
                # Extract prompt from the creative
                prompt = creative.get("prompt", "") if isinstance(creative, dict) else str(creative)
                if not prompt:
                    continue
                    
                status_queue.put({
                    "type": "update",
                    "agent": "Image Generator",
                    "message": f"🎨 Generating image {i+1}/3: {prompt[:60]}..."
                })
                
                # Generate image via FLUX.1-schnell
                image = client.text_to_image(
                    prompt,
                    model="black-forest-labs/FLUX.1-schnell",
                    width=1024,
                    height=1024,
                    num_inference_steps=8,
                )
                
                # Save image to disk
                image_filename = f"ad_creative_{uuid.uuid4().hex[:8]}.png"
                image_path = IMAGES_DIR / image_filename
                image.save(str(image_path))
                
                # Emit SSE event with image URL
                status_queue.put({
                    "type": "image_generated",
                    "creative_index": i,
                    "image_url": f"/images/{image_filename}",
                    "prompt": prompt[:100]
                })
                
                print(f"[OK] Generated image {i+1}: {image_filename}")
                
            except Exception as img_err:
                print(f"[WARN] Failed to generate image {i+1}: {str(img_err)}")
                status_queue.put({
                    "type": "update",
                    "agent": "Image Generator",
                    "message": f"⚠️ Could not generate image {i+1}: {str(img_err)[:80]}"
                })
    except Exception as e:
        print(f"[ERROR] Image generation setup failed: {str(e)}")
        status_queue.put({
            "type": "update",
            "agent": "Image Generator",
            "message": f"⚠️ Image generation unavailable: {str(e)[:80]}"
        })


def run_crew_campaign(
    product_name: str,
    brand_guidelines: str,
    status_queue: queue.Queue
):
    """
    Runs the CrewAI process synchronously. This will be executed in a separate thread.
    We pass a queue so we can send status updates back to the async generator.
    """
    try:
        # Initialize LLM
        llm = LLM(
            model=LOCAL_MODEL_NAME,
            base_url=LOCAL_MODEL_SERVER,
            api_key="not-required",
            temperature=0.7,
            max_tokens=2048,
        )

        # Helper to push updates to the SSE stream
        def send_update(agent_role: str, message: str):
            status_queue.put({"type": "update", "agent": agent_role, "message": message})

        # Step callbacks for agents (triggers when an agent makes a decision/tool call)
        def make_step_callback(agent_role: str):
            def callback(step_output):
                # Check for tool usage
                if hasattr(step_output, 'tool') and step_output.tool:
                    status_queue.put({
                        "type": "tool_call",
                        "agent_name": agent_role,
                        "tool_name": step_output.tool,
                        "query": step_output.tool_input if hasattr(step_output, 'tool_input') else ""
                    })
                else:
                    send_update(agent_role, f"{agent_role} is thinking...")
            return callback

        # Task callback (triggers when an entire task finishes to send the structured JSON back)
        def task_completed_callback(task_output):
            try:
                import json
                
                # Extract agent name safely
                agent_name = "Unknown Agent"
                if hasattr(task_output, 'agent'):
                    if isinstance(task_output.agent, str):
                        agent_name = task_output.agent
                    elif hasattr(task_output.agent, 'role'):
                        agent_name = task_output.agent.role
                
                # Try multiple approaches to get parsed JSON content
                parsed_content = None
                
                # Approach 1: Check if CrewAI already parsed it
                if hasattr(task_output, 'pydantic') and task_output.pydantic:
                    parsed_content = task_output.pydantic.model_dump()
                elif hasattr(task_output, 'json_dict') and task_output.json_dict:
                    parsed_content = task_output.json_dict
                
                # Approach 2: Parse manually from raw text
                if not parsed_content and hasattr(task_output, 'raw') and task_output.raw:
                    raw = task_output.raw
                    # Strip markdown code fences
                    cleaned = raw.replace("```json", "").replace("```", "").strip()
                    try:
                        parsed_content = json.loads(cleaned)
                    except json.JSONDecodeError:
                        # Try to extract JSON from the text (find first { to last })
                        start = cleaned.find('{')
                        end = cleaned.rfind('}')
                        if start != -1 and end != -1 and end > start:
                            try:
                                parsed_content = json.loads(cleaned[start:end+1])
                            except json.JSONDecodeError:
                                pass
                
                # If still nothing, use raw text as fallback
                if not parsed_content:
                    parsed_content = {"raw_text": getattr(task_output, 'raw', 'No output available')}
                    print(f"[WARN] Could not parse JSON for {agent_name}")
                
                # Smart unwrap: if the LLM wrapped output in a single key like
                # {"CopywriterOutput": {"social_posts": ...}}, unwrap it
                if isinstance(parsed_content, dict) and len(parsed_content) == 1:
                    single_key = list(parsed_content.keys())[0]
                    inner = parsed_content[single_key]
                    schema_names = ['StrategistOutput', 'CopywriterOutput', 'DesignerOutput', 'ManagerOutput',
                                    'strategist_output', 'copywriter_output', 'designer_output', 'manager_output']
                    if single_key in schema_names and isinstance(inner, dict):
                        print(f"[INFO] Unwrapping {single_key} wrapper for {agent_name}")
                        parsed_content = inner
                
                # Identify the output type based on the agent
                output_mappings = {
                    "Market Research Strategist": "strategic_brief",
                    "Creative Copywriter": "copy_and_outline",
                    "Creative Ad Designer": "ad_creatives",
                    "Brand Manager & Quality Controller": "manager_review"
                }
                output_type = output_mappings.get(agent_name, "unknown")

                # Send an explicit task_result event
                status_queue.put({
                    "type": "task_result",
                    "agent_name": agent_name,
                    "status": "completed",
                    "output_type": output_type,
                    "content": parsed_content
                })
                print(f"[OK] Task result emitted for {agent_name} (type={output_type})")
                
                # If this is the Designer agent, kick off image generation!
                if output_type == "ad_creatives":
                    creatives_list = parsed_content.get("ad_creatives", [])
                    if creatives_list and isinstance(creatives_list, list):
                        status_queue.put({
                            "type": "update",
                            "agent": "Image Generator",
                            "message": f"🖼️ Starting AI image generation for {len(creatives_list)} ad creatives..."
                        })
                        generate_ad_images(creatives_list, status_queue)
                    
            except Exception as e:
                import traceback
                traceback.print_exc()
                status_queue.put({
                    "type": "task_result",
                    "agent_name": "Unknown Agent",
                    "status": "completed",
                    "output_type": "unknown",
                    "content": {"raw_text": f"Error processing output: {str(e)}"}
                })

        # Create Agents
        agents = create_agents(llm=llm, brand_guidelines=brand_guidelines)
        
        # Attach callbacks to agents to intercept their progress
        for agent_name, agent_obj in agents.items():
            agent_obj.step_callback = make_step_callback(agent_obj.role)

        # Create Tasks
        tasks = create_tasks(
            agents=agents,
            product_name=product_name,
            brand_guidelines=brand_guidelines,
        )

        status_queue.put({"type": "status", "message": "Assembling the crew..."})

        marketing_crew = Crew(
            agents=list(agents.values()),
            tasks=tasks,
            process=Process.sequential,
            verbose=False,
            task_callback=task_completed_callback
        )

        status_queue.put({"type": "status", "message": f"Starting campaign for: {product_name}"})

        # Run the crew (this is a blocking operation)
        result = marketing_crew.kickoff()

        # Send final result
        status_queue.put({
            "type": "complete",
            "message": "Campaign completed successfully.",
            "result": str(result)
        })

    except Exception as e:
        status_queue.put({"type": "error", "message": str(e)})


@app.post("/api/run-campaign")
async def run_campaign_endpoint(request: Request, payload: CampaignRequest):
    """
    Starts the marketing campaign and streams the progress back to the client via SSE.
    """
    # A thread-safe queue to communicate between the CrewAI thread and this async generator
    status_queue = queue.Queue()
    loop = asyncio.get_running_loop()

    # Start the CrewAI sequence in a background thread
    executor = ThreadPoolExecutor(max_workers=1)
    future = loop.run_in_executor(
        executor,
        run_crew_campaign,
        payload.product_name,
        payload.brand_guidelines,
        status_queue
    )

    async def event_generator():
        import json
        
        while True:
            try:
                # Non-blocking get from queue
                message = status_queue.get_nowait()
                
                try:
                    # We JSON-encode the dictionary so the frontend can reliably parse it
                    json_message = json.dumps(message, default=str)
                    yield {
                        "event": "update",
                        "data": json_message
                    }
                except Exception as json_err:
                    yield {
                        "event": "update",
                        "data": json.dumps({"type": "error", "message": f"Failed to encode message: {str(json_err)}"})
                    }
                
                if message.get("type") in ["complete", "error"]:
                    break
            except queue.Empty:
                await asyncio.sleep(0.5)
                
    return EventSourceResponse(event_generator())

@app.get("/api/health")
def health_check():
    return {"status": "ok"}
