import os
from fastapi import FastAPI
from pydantic import BaseModel
from groq import Groq
from tavily import TavilyClient
from dotenv import load_dotenv
from database import save_rti_case, get_expired_cases, update_case_status, get_pending_cases_near_deadline
from datetime import date
from apscheduler.schedulers.background import BackgroundScheduler

load_dotenv()

app = FastAPI()

groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))
tavily = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))

def ask_ai(prompt):
    response = groq_client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}]
    )
    return response.choices[0].message.content.strip()

def classifier_agent(problem):
    return ask_ai(f"""
You are an expert on Indian government departments.
Read this citizen problem and identify which government department is responsible.
Reply ONLY in this exact format:
DEPARTMENT: [full department name] | LEVEL: [Central/State/Municipal] | CITY: [city name or Unknown]

Problem: {problem}
""")

def pio_finder_agent(department, city):
    try:
        results = tavily.search(
            query=f"Public Information Officer {department} {city} India RTI address email 2024",
            max_results=3
        )
        search_info = " ".join([r["content"][:300] for r in results["results"]]) if results["results"] else "Not found"
    except:
        search_info = "Search unavailable"
    return ask_ai(f"""
Based on this search information, provide complete PIO contact details.
Department: {department}
City: {city}
Search results: {search_info}

Reply in exactly this format:
PIO NAME: [name or To be verified]
OFFICE: [complete office name and address]
EMAIL: [email or Check official website]
HOW TO FILE: [Online via rtionline.gov.in / By post]
FEE: [Rs 10 for Central / Rs 10-50 for State / Free for BPL]
""")

def drafting_agent(problem, department, city, pio_details):
    today = date.today().strftime("%d %B %Y")
    return ask_ai(f"""
You are an expert RTI lawyer in India.
Draft a complete legally correct RTI application letter.

Citizen problem: {problem}
Department: {department}
City: {city}
PIO Details: {pio_details}
Date: {today}

Rules:
1. Address letter to PIO with full office details
2. Cite Section 6(1) of Right to Information Act 2005
3. Write exactly 4 specific factual questions asking for documents and records
4. Include willingness to pay prescribed fee
5. Include Section 6(3) transfer clause
6. End with Section 7(1) — request reply within 30 days
7. Format as proper formal letter

Write the complete RTI letter:
""")

def first_appeal_agent(case):
    return ask_ai(f"""
Draft a First Appeal under Section 19(1) of RTI Act 2005.
Department: {case[5]}
Problem: {case[4]}
Original RTI filed: {case[11]}
PIO did not respond in 30 days — deemed refusal under Section 7(2).
Address to First Appellate Authority.
Request decision within 30 days per Section 19(6).
Write complete First Appeal letter:
""")

def followup_agent_run():
    print(f"Follow Up Agent running at {date.today()}")
    near_deadline = get_pending_cases_near_deadline()
    for case in near_deadline:
        print(f"Case {case[0]} deadline approaching in 2 days")
    expired = get_expired_cases()
    for case in expired:
        appeal = first_appeal_agent(case)
        update_case_status(case[0], 'appeal_filed', appeal)
        print(f"First Appeal generated for Case {case[0]}")

class RTIRequest(BaseModel):
    problem: str
    citizen_name: str = "Citizen"
    phone_number: str = ""
    city: str = "Unknown"

@app.post("/generate-rti")
async def orchestrator(request: RTIRequest):
    classification = classifier_agent(request.problem)
    department = "Government Department"
    level = "Unknown"
    city = request.city

    if "DEPARTMENT:" in classification:
        department = classification.split("DEPARTMENT:")[1].split("|")[0].strip()
    if "LEVEL:" in classification:
        level = classification.split("LEVEL:")[1].split("|")[0].strip()
    if "CITY:" in classification and city == "Unknown":
        city = classification.split("CITY:")[1].strip()

    pio_details = pio_finder_agent(department, city)
    rti_letter = drafting_agent(request.problem, department, city, pio_details)

    case_id, deadline_date = save_rti_case(
        phone_number=request.phone_number,
        citizen_name=request.citizen_name,
        problem_text=request.problem,
        department=department,
        level=level,
        city=city,
        pio_details=pio_details,
        rti_letter=rti_letter
    )

    return {
        "case_id": case_id,
        "department": department,
        "level": level,
        "city": city,
        "pio_details": pio_details,
        "rti_letter": rti_letter,
        "deadline_date": deadline_date,
        "status": "success"
    }

@app.get("/case/{case_id}")
async def get_case(case_id: int):
    from database import get_case_by_id
    case = get_case_by_id(case_id)
    if case:
        return {"case": case}
    return {"error": "Case not found"}

@app.get("/stats")
async def get_stats():
    from database import get_dashboard_stats
    total, pending, resolved, appeals = get_dashboard_stats()
    return {"total": total, "pending": pending, "resolved": resolved, "appeals": appeals}

@app.get("/run-followup")
async def run_followup():
    followup_agent_run()
    return {"status": "Follow up agent completed"}

@app.get("/")
async def home():
    return {"status": "RTI Justice Agent is running!"}

scheduler = BackgroundScheduler()
scheduler.add_job(followup_agent_run, 'cron', hour=8, minute=0)
scheduler.start()