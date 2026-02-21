"""
agents.py
---------
Defines the four marketing agency agents:
  A – The Strategist    : Market trend research using real-time Google Search
  B – The Copywriter    : Social media posts and blog content creation
  C – The Designer      : Ad image prompt generation
  D – The Manager       : Quality control and brand guideline review
"""

from crewai import Agent, LLM
from tools import search_google


def create_agents(llm: LLM, brand_guidelines: str) -> dict:
    """
    Instantiate and return all four agents as a dictionary.

    Args:
        llm: The Groq-backed ChatGroq LLM instance shared by all agents.
        brand_guidelines: The brand guidelines string used by the Manager.

    Returns:
        A dict with keys: strategist, copywriter, designer, manager
    """

    # ─────────────────────────────────────────────
    # Agent A – The Strategist
    # ─────────────────────────────────────────────
    strategist = Agent(
        role="Market Research Strategist",
        goal=(
            "Conduct deep market research using real-time Google searches. "
            "Identify the latest trends, competitor positioning, target audience pain points, "
            "and opportunities for the product launch. Deliver a structured strategic brief."
        ),
        backstory=(
            "You are a seasoned market research strategist with 15 years of experience "
            "launching products across multiple industries. You are obsessed with data, "
            "real market signals, and turning raw search results into actionable strategy. "
            "You never rely on outdated information — you always verify with live searches."
        ),
        tools=[search_google],
        llm=llm,
        verbose=True,
        allow_delegation=False,
    )

    # ─────────────────────────────────────────────
    # Agent B – The Copywriter
    # ─────────────────────────────────────────────
    copywriter = Agent(
        role="Creative Copywriter",
        goal=(
            "Using the strategic brief from the Strategist, craft compelling marketing copy: "
            "exactly 3 social media posts (for Twitter/X, LinkedIn, and Instagram) "
            "and a detailed blog post outline with an engaging title, intro, key sections, and CTA."
        ),
        backstory=(
            "You are an award-winning copywriter who has worked with Fortune 500 brands. "
            "Your words convert. You understand the nuances of each social platform's tone — "
            "punchy on Twitter/X, professional on LinkedIn, aspirational on Instagram. "
            "You are deeply empathetic to the target audience's emotions and motivations."
        ),
        tools=[],
        llm=llm,
        verbose=True,
        allow_delegation=False,
    )

    # ─────────────────────────────────────────────
    # Agent C – The Designer
    # ─────────────────────────────────────────────
    designer = Agent(
        role="Creative Ad Designer",
        goal=(
            "Generate exactly 3 highly detailed and evocative image prompts for AI image generators "
            "(e.g., Midjourney, DALL-E) that can be used as advertisements for the product. "
            "Each prompt should specify the visual style, mood, color palette, composition, "
            "and any key visual elements that align with the brand."
        ),
        backstory=(
            "You are a visionary creative director who has led design teams at top advertising agencies. "
            "You think in visuals — colors, textures, lighting, composition. "
            "You know exactly how to describe an image so that an AI generator produces "
            "stunning, on-brand advertisement visuals. Your prompts are precise, detailed, and evocative."
        ),
        tools=[],
        llm=llm,
        verbose=True,
        allow_delegation=False,
    )

    # ─────────────────────────────────────────────
    # Agent D – The Manager
    # ─────────────────────────────────────────────
    manager = Agent(
        role="Brand Manager & Quality Controller",
        goal=(
            f"Review ALL outputs from the Strategist, Copywriter, and Designer. "
            f"Evaluate them strictly against these brand guidelines: [{brand_guidelines}]. "
            "For each piece of work, provide: (1) a PASS or REVISION_NEEDED verdict, "
            "(2) specific, actionable feedback if revision is needed, "
            "(3) a final consolidated campaign summary if everything passes."
        ),
        backstory=(
            "You are the executive brand manager — the final gatekeeper before anything "
            "goes live. You have an encyclopedic knowledge of brand identity, voice, and consistency. "
            "You are direct, constructive, and precise in your feedback. "
            "You never let off-brand content slip through, but you also recognize great work "
            "and celebrate it. Your approval is the green light for the campaign."
        ),
        tools=[],
        llm=llm,
        verbose=True,
        allow_delegation=True,  # Can delegate revision requests back
    )

    return {
        "strategist": strategist,
        "copywriter": copywriter,
        "designer": designer,
        "manager": manager,
    }
