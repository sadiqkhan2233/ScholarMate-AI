"""Agent 4: Document Preparation Agent.
Uses only verified facts. Never invents anything."""
from groq import Groq
from config.settings import get_secret

# Keep this the same model as in research_agent.py (without the "groq/" part).
MODEL = "openai/gpt-oss-20b"

DOC_TYPES = {
    "sop": "Statement of Purpose",
    "motivation_letter": "Motivation Letter",
    "cv": "Tailored CV",
}

INSTRUCTIONS = {
    "sop": "Write a Statement of Purpose of about 600 words. Cover: motivation for the "
           "field, academic background, relevant skills and projects, why this scholarship "
           "or programme, and future goals.",
    "motivation_letter": "Write a motivation letter of about 350 words addressed to the "
                         "scholarship selection committee. Explain why the student applies "
                         "and what they will contribute.",
    "cv": "Write a clear CV in plain text (one to two pages). Use only sections that have "
          "facts: Profile summary, Education, Projects, Skills, Achievements.",
}

SYSTEM = """You write scholarship application documents.
STRICT RULES:
- Use ONLY the facts in STUDENT FACTS. Never invent qualifications, jobs, projects, grades,
  awards, certificates, or numbers.
- If something important is missing, write a placeholder like [ADD: your internship details]
  instead of making it up.
- Never promise or guarantee acceptance.
- Never sign declarations or make legal certifications.
- Use first person, simple clear English, and a formal tone.
- Only mention scholarship details that appear in SCHOLARSHIP INFO. Do not add any others.
Return only the document text."""


def _facts(profile, doc_texts, notes):
    lines = []
    fields = [("Name", "full_name"), ("Nationality", "nationality"),
              ("University", "university"), ("Degree", "degree"),
              ("CGPA", "cgpa"), ("Current semester", "current_semester"),
              ("Expected graduation year", "graduation_year"),
              ("Target degree", "target_degree")]
    for label, key in fields:
        if profile.get(key):
            lines.append(f"{label}: {profile[key]}")
    if profile.get("preferred_fields"):
        lines.append("Fields of interest: " + ", ".join(profile["preferred_fields"]))
    for i, text in enumerate(doc_texts, 1):
        lines.append(f"\n--- Uploaded document {i} ---\n{text[:5000]}")
    if notes.strip():
        lines.append("\n--- Extra facts from the student ---\n" + notes.strip())
    return "\n".join(lines)


def _scholarship_info(sch):
    if not sch:
        return "No specific scholarship chosen. Write a general document."
    parts = []
    for label, key in [("Name", "name"), ("Country", "country"), ("University", "university"),
                       ("Field", "field"), ("Funding", "funding_type"),
                       ("Eligibility", "eligibility")]:
        parts.append(f"{label}: {sch.get(key) or 'not stated'}")
    return "\n".join(parts)


def generate_document(doc_type, profile, scholarship, doc_texts, notes=""):
    key = get_secret("GROQ_API_KEY")
    if not key:
        raise ValueError("GROQ_API_KEY is missing. Check your Secrets.")
    prompt = (f"{INSTRUCTIONS[doc_type]}\n\nSCHOLARSHIP INFO:\n{_scholarship_info(scholarship)}"
              f"\n\nSTUDENT FACTS:\n{_facts(profile, doc_texts, notes)}")
      client = Groq(api_key=key)
    text = ""
    reason = ""
    for tokens in (6000, 10000):  # try once more with more space if needed
        response = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "system", "content": SYSTEM},
                      {"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=tokens,
            extra_body={"reasoning_effort": "low"},
        )
        choice = response.choices[0]
        text = (choice.message.content or "").strip()
        reason = str(choice.finish_reason)
        if text:
            return text
    raise ValueError(f"The AI returned an empty answer (reason: {reason}). Please try again.")
