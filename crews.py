"""
CrewAI crew definitions: research stage → analysis stage.
Loads LLM configuration from environment (see .env.example).
"""

from __future__ import annotations

import os

from crewai import Agent, Crew, LLM, Process, Task
from dotenv import load_dotenv

load_dotenv()


def get_llm() -> LLM:
    api_key = os.getenv("DEEPSEEK_API_KEY")
    if not api_key:
        raise RuntimeError(
            "Missing DEEPSEEK_API_KEY. Copy .env.example to .env and set your key."
        )
    return LLM(
        model=os.getenv("DEEPSEEK_MODEL", "deepseek-chat"),
        base_url=os.getenv("DEEPSEEK_API_BASE", "https://api.deepseek.com"),
        api_key=api_key,
    )


def build_crews() -> list[Crew]:
    """Return two crews: research (topic in) → analysis (previous_result in)."""
    llm = get_llm()

    researcher = Agent(
        role="Researcher",
        goal="Collect clear, factual points about the assigned topic.",
        backstory=(
            "You are a careful research assistant who prioritizes accuracy "
            "and structured bullet-style summaries."
        ),
        llm=llm,
        verbose=True,
    )
    research_task = Task(
        description=(
            "Research the topic: {topic}. "
            "Produce 3–5 bullet points covering the most important facts or trends. "
            "Keep each bullet to 1–2 sentences."
        ),
        expected_output="A bullet list of research findings with brief explanations.",
        agent=researcher,
    )
    research_crew = Crew(
        agents=[researcher],
        tasks=[research_task],
        process=Process.sequential,
        verbose=True,
    )

    analyst = Agent(
        role="Analyst",
        goal="Critically interpret prior research output and note strengths and gaps.",
        backstory=(
            "You are a strategic analyst who evaluates evidence, assumptions, "
            "and what is still unknown."
        ),
        llm=llm,
        verbose=True,
    )
    analysis_task = Task(
        description=(
            "Here is the research output to analyze:\n{previous_result}\n\n"
            "Write two short paragraphs: (1) strengths of the material, "
            "(2) limitations, risks, or missing information."
        ),
        expected_output="Two paragraphs of critical analysis.",
        agent=analyst,
    )
    analysis_crew = Crew(
        agents=[analyst],
        tasks=[analysis_task],
        process=Process.sequential,
        verbose=True,
    )

    return [research_crew, analysis_crew]
