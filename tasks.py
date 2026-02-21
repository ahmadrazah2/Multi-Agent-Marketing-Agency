"""
tasks.py
--------
Defines the four tasks for the Marketing Agency crew, one per agent.
Tasks are chained so that each agent's output feeds the next.
We instruct the LLM to return JSON, but parse it manually in the backend
callback for maximum resilience with local models.
"""

from crewai import Task
from crewai import Agent


def create_tasks(
    agents: dict,
    product_name: str,
    brand_guidelines: str,
) -> list[Task]:
    """
    Create and return the ordered list of tasks for the crew.
    """

    strategist: Agent = agents["strategist"]
    copywriter: Agent = agents["copywriter"]
    designer: Agent = agents["designer"]
    manager: Agent = agents["manager"]

    # ─────────────────────────────────────────────
    # Task 1 – Market Research (Strategist)
    # ─────────────────────────────────────────────
    market_research_task = Task(
        description=(
            f"You are launching a new product called **{product_name}**.\n\n"
            "Using the Google Search tool, research the following FOUR areas. "
            "Perform at least one real-time search per area:\n\n"
            f"1. **Market Trends**: Search 'latest market trends {product_name} 2025' "
            "and identify 3-5 key trends.\n"
            f"2. **Competitor Analysis**: Search 'top competitors {product_name}' and "
            "summarize what the top 3 competitors are doing.\n"
            f"3. **Target Audience**: Search 'target audience for {product_name}' and define "
            "the primary and secondary audience personas with demographics and pain points.\n"
            f"4. **Launch Opportunities**: Search 'best marketing channels product launch {product_name}' "
            "and recommend the top 3 channels.\n\n"
            "Return your answer as a single JSON object with these exact keys:\n"
            '  "market_trends": ["trend1", "trend2", ...],\n'
            '  "competitors": ["competitor1 strategy", ...],\n'
            '  "target_audience": {"primary": "...", "secondary": "..."},\n'
            '  "recommended_channels": ["channel1", ...]\n'
            "Do NOT wrap the JSON inside any other key. Return only the flat JSON object."
        ),
        expected_output="A JSON object with market_trends, competitors, target_audience, and recommended_channels.",
        agent=strategist,
    )

    # ─────────────────────────────────────────────
    # Task 2 – Copywriting (Copywriter)
    # ─────────────────────────────────────────────
    copywriting_task = Task(
        description=(
            f"Using the Strategic Market Brief provided by the Strategist for **{product_name}**, "
            "create the following marketing content:\n\n"
            "**Social Media Posts** – Write exactly 3 platform-specific posts:\n"
            "  - Twitter/X: Max 280 chars. Punchy, conversational, with 2-3 relevant hashtags.\n"
            "  - LinkedIn: 150-200 words. Professional, data-driven, thought leadership tone.\n"
            "  - Instagram: 100-150 words. Aspirational, emotional, lifestyle-focused with 5 hashtags.\n\n"
            "**Blog Post Outline** – Create a detailed outline for a 1500-word blog post:\n"
            "  - SEO-optimized title\n"
            "  - 4-5 main section headings\n"
            "  - Conclusion with a clear Call-To-Action (CTA)\n\n"
            f"Brand guidelines to follow: {brand_guidelines}\n\n"
            "Return your answer as a single flat JSON object with these exact keys:\n"
            '  "social_posts": {\n'
            '    "twitter": {"content": "...", "hashtags": ["#tag1", "#tag2"]},\n'
            '    "linkedin": {"content": "...", "hashtags": ["#tag1"]},\n'
            '    "instagram": {"content": "...", "hashtags": ["#tag1", "#tag2"]}\n'
            "  },\n"
            '  "blog_outline": {"title": "...", "sections": ["Section 1", "Section 2"], "cta": "..."}\n\n'
            "IMPORTANT: Do NOT wrap the JSON inside any other key like 'CopywriterOutput'. "
            "Return ONLY the flat JSON object starting with { and ending with }."
        ),
        expected_output="A flat JSON object with social_posts and blog_outline keys.",
        agent=copywriter,
        context=[market_research_task],
    )

    # ─────────────────────────────────────────────
    # Task 3 – Design Prompts (Designer)
    # ─────────────────────────────────────────────
    design_task = Task(
        description=(
            f"Based on the strategic brief and copywriting for **{product_name}**, "
            "generate exactly **3 detailed AI image prompts** for advertisement creatives.\n\n"
            "Each prompt must include ALL of the following elements:\n"
            "  - **Subject**: What is the main visual focus?\n"
            "  - **Setting/Background**: Where does the scene take place?\n"
            "  - **Visual Style**: Photorealistic, illustrated, 3D render, etc.\n"
            "  - **Mood/Atmosphere**: Energetic, calm, luxurious, adventurous, etc.\n"
            "  - **Color Palette**: Specify exact colors or color families.\n"
            "  - **Composition**: Close-up, wide shot, bird's-eye view, etc.\n"
            "  - **Intended Platform**: Which social media platform is this ad for?\n\n"
            f"Brand guidelines to follow: {brand_guidelines}\n\n"
            "Return your answer as a single flat JSON object with this exact key:\n"
            '  "ad_creatives": [\n'
            '    {"platform": "...", "prompt": "...", "style": "...", "mood": "...", "color_palette": "..."},\n'
            "    ...(exactly 3 items)\n"
            "  ]\n\n"
            "IMPORTANT: Do NOT wrap the JSON inside any other key. "
            "Return ONLY the flat JSON object."
        ),
        expected_output="A flat JSON object with an ad_creatives array of 3 items.",
        agent=designer,
        context=[market_research_task, copywriting_task],
    )

    # ─────────────────────────────────────────────
    # Task 4 – Review & Quality Control (Manager)
    # ─────────────────────────────────────────────
    review_task = Task(
        description=(
            f"You are the Brand Manager. Review ALL outputs produced for **{product_name}**:\n"
            "  1. The Strategic Market Brief (from the Strategist)\n"
            "  2. The Social Media Posts and Blog Post Outline (from the Copywriter)\n"
            "  3. The Three Ad Image Prompts (from the Designer)\n\n"
            f"Evaluate EVERY piece strictly against these brand guidelines: [{brand_guidelines}]\n\n"
            "For EACH piece of work, provide Feedback:\n"
            "  PASS – if it fully meets brand guidelines, explain why.\n"
            "  REVISION NEEDED – if it falls short, provide actionable feedback.\n\n"
            "Return your answer as a single flat JSON object with these exact keys:\n"
            '  "verdict": "PASS" or "REVISION_NEEDED",\n'
            '  "feedback": ["feedback item 1", "feedback item 2", ...],\n'
            '  "final_summary": "Overall campaign summary"\n\n'
            "IMPORTANT: Do NOT wrap the JSON inside any other key. "
            "Return ONLY the flat JSON object."
        ),
        expected_output="A flat JSON object with verdict, feedback, and final_summary.",
        agent=manager,
        context=[market_research_task, copywriting_task, design_task],
    )

    return [market_research_task, copywriting_task, design_task, review_task]
