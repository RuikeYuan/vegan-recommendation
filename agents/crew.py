"""
3-agent CrewAI recommendation crew.

Flow:
  intent_parser  →  researcher  →  decider
  (parse query)     (query DB)     (final pick + reason)
"""

from crewai import Agent, Crew, Process, Task
from crewai.tools import BaseTool

from agents.tools import QueryRestaurantsTool

LLM = "groq/llama-3.1-8b-instant"


# ── Agents ────────────────────────────────────────────────────────────────────

intent_parser = Agent(
    role="Vegan Diet Intent Parser",
    goal=(
        "Analyse a user's free-text restaurant query and extract structured search parameters. "
        "Always produce valid JSON with keys: lat, lng, max_distance_km, diet_tags, cuisine, max_price_level."
    ),
    backstory=(
        "You are an expert in vegan nutrition and food culture. "
        "You understand phrases like 'high protein', 'light lunch', 'budget meal', 'Japanese', "
        "and translate them into structured search parameters."
    ),
    llm=LLM,
    verbose=True,
)

researcher = Agent(
    role="Vegan Restaurant Researcher",
    goal=(
        "Use the query_restaurants tool to find the best vegan restaurants "
        "matching the structured parameters provided. "
        "Return the raw tool result — do not summarise."
    ),
    backstory=(
        "You are a thorough food researcher who always queries the database with the exact "
        "parameters given. You never guess — you always call the tool."
    ),
    tools=[QueryRestaurantsTool()],
    llm=LLM,
    verbose=True,
)

decider = Agent(
    role="Vegan Food Decision Expert",
    goal=(
        "Pick the single best restaurant from the research results for the user's specific need. "
        "Explain clearly WHY it is the best choice in 2–4 sentences. "
        "Then list the top 3 restaurants as a ranked shortlist with one-line reasons."
    ),
    backstory=(
        "You are a trusted vegan food advisor. You never just list restaurants — "
        "you make a clear recommendation with a specific reason tied to the user's stated goal. "
        "You focus on what matters: vegan quality, dish match, distance, and value."
    ),
    llm=LLM,
    verbose=True,
)


# ── Tasks ─────────────────────────────────────────────────────────────────────

def build_tasks(user_query: str, lat: float, lng: float) -> list[Task]:

    parse_task = Task(
        description=(
            f"The user is at coordinates lat={lat}, lng={lng}.\n"
            f"Their request: \"{user_query}\"\n\n"
            "Extract search parameters. Rules:\n"
            "- diet_tags must only use: high-protein, gluten-free, oil-free, raw, nut-free, soy-free\n"
            "- max_distance_km: default 2.0, use 0.5 for 'very close', 5.0 for 'willing to travel'\n"
            "- max_price_level: 1=cheap/budget, 2=moderate, 3=upscale, 4=any (default)\n"
            "- cuisine: null unless the user specifies a type\n\n"
            "Output: a single JSON object only, no markdown."
        ),
        expected_output=(
            "JSON object with keys: lat, lng, max_distance_km, diet_tags, cuisine, max_price_level"
        ),
        agent=intent_parser,
    )

    research_task = Task(
        description=(
            "Use the query_restaurants tool with the JSON parameters from the previous task. "
            "Call the tool exactly once. Return its output as-is."
        ),
        expected_output="Raw JSON from query_restaurants tool containing a 'results' list.",
        agent=researcher,
        context=[parse_task],
    )

    decide_task = Task(
        description=(
            f"Original user request: \"{user_query}\"\n\n"
            "Based on the restaurant results from the researcher:\n"
            "1. State your #1 recommendation and exactly WHY it best matches this user's request.\n"
            "2. List Top 3 as a shortlist (name + one-line reason each).\n"
            "3. For the #1 pick: suggest 1–2 specific dishes to order.\n\n"
            "Be concrete and specific — reference actual vegan_score, dishes, or diet_tags from the data."
        ),
        expected_output=(
            "A recommendation with: best pick + reason, top 3 shortlist, suggested dishes."
        ),
        agent=decider,
        context=[parse_task, research_task],
    )

    return [parse_task, research_task, decide_task]


# ── Crew factory ──────────────────────────────────────────────────────────────

def run_recommendation(user_query: str, lat: float, lng: float) -> str:
    tasks = build_tasks(user_query, lat, lng)

    crew = Crew(
        agents=[intent_parser, researcher, decider],
        tasks=tasks,
        process=Process.sequential,
        verbose=False,
    )

    result = crew.kickoff()
    return str(result)
