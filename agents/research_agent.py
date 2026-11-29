"""Agent 1: Scholarship Research Agent."""
import json
import re
import time
from crewai import Agent, Task, Crew, LLM
from config.settings import get_secret
from tools.tavily_search import search_web
from utils.validators import clean_scholarship

# If Groq says "model not found", check console.groq.com/docs/models
# and change this one line.
GROQ_MODEL = "groq/llama-3.3-70b-versatile"

RESEARCH_TARGETS = {
    "international": [
        "Chevening scholarship Pakistan master's",
        "DAAD scholarship Pakistan master's finance",
        "Australia Awards scholarship Pakistan master's",
        "Fulbright scholarship Pakistan master's USEFP",
        "Turkiye Scholarships international master's",
        "Erasmus Mundus master's finance scholarship",
    ],
    "domestic": [
        "HEC Pakistan scholarship master's",
        "Pakistan fully funded scholarship master's finance accounting",
    ],
}


def build_agent():
    key = get_secret("GROQ_API_KEY")
    if not key:
        raise ValueError("GROQ_API_KEY is missing. Check your Secrets.")
    llm = LLM(model=GROQ_MODEL, api_key=key, temperature=0)
    return Agent(
        role="Scholarship Research Analyst",
        goal="Extract accurate scholarship details using only the given sources.",
        backstory="You are careful and honest. You never guess. "
                  "If information is missing you write null.",
        llm=llm,
        verbose=False,
        allow_delegation=False,
    )


def make_prompt(results):
    blocks = []
    for i, r in enumerate(results, 1):
        content = (r["content"] or "")[:1500]
        blocks.append(f"[Source {i}] {r['url']}\n{content}")
    sources = "\n\n".join(blocks).replace("{", "(").replace("}", ")")
    return f"""Read the web search results below and extract scholarships for Master's students.

RULES:
- Use ONLY information written in the sources. Never guess.
- If something is not stated, use null.
- Do not invent dates, links or requirements.
- Dates must be YYYY-MM-DD, only if a full date is clearly stated.
- Return ONLY a JSON list. No other text.

Each item must have these keys: source_number, name, country, university, degree, field,
funding_type (fully_funded or partially_funded or unknown), funding_coverage, eligibility,
nationality_requirement, min_cgpa (a number), ielts_requirement, opening_date, deadline,
status (open or closed or upcoming or unknown).

SOURCES:
{sources}"""


def parse_json_list(text):
    text = re.sub(r"```json|```", "", text).strip()
    start, end = text.find("["), text.rfind("]")
    if start == -1 or end == -1:
        return []
    try:
        return json.loads(text[start:end + 1])
    except json.JSONDecodeError:
        return []


def research_query(query, scholarship_type, agent):
    results = search_web(query, max_results=5)
    if not results:
        return []
    task = Task(
        description=make_prompt(results),
        expected_output="A JSON list of scholarships",
        agent=agent,
    )
    output = Crew(agents=[agent], tasks=[task], verbose=False).kickoff()
    text = getattr(output, "raw", None) or str(output)

    rows = []
    for item in parse_json_list(text):
        if not isinstance(item, dict):
            continue
        try:
            idx = int(item.get("source_number"))
        except (TypeError, ValueError):
            continue
        if not 1 <= idx <= len(results):
            continue
        row = clean_scholarship(item, results[idx - 1]["url"], scholarship_type)
        if row:
            rows.append(row)
    return rows


def run_research(queries, scholarship_type):
    agent = build_agent()
    found = {}  # same link = same scholarship (no duplicates)
    for q in queries:
        try:
            for row in research_query(q, scholarship_type, agent):
                found[row["official_url"]] = row
            print(f"✅ Done: {q}")
        except Exception as e:
            print(f"⚠️ Skipped '{q}': {e}")
        time.sleep(3)  # small pause to respect free-tier limits
    return list(found.values())
