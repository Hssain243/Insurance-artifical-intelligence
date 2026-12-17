import os
import shutil
import html
import json
import re
import urllib.parse
import urllib.request
from pathlib import Path

from fastapi import FastAPI, UploadFile, File
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import Insurance


BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
UPLOAD_DIR = BASE_DIR / "insurance_documents"
UPLOAD_DIR.mkdir(exist_ok=True)

Insurance.load_dotenv(BASE_DIR / ".env")

def create_chatbot():
    chunks = Insurance.load_pdf_pages()
    return Insurance.InsuranceChatbot(chunks)


chatbot = create_chatbot()


def search_google(query: str, limit: int = 3):
    """Fetch public search snippets for a web fallback."""
    results = []
    params = urllib.parse.urlencode({"q": query})
    urls = [
        f"https://www.google.com/search?{params}",
        f"https://html.duckduckgo.com/html/?{params}",
    ]

    for url in urls:
        try:
            request = urllib.request.Request(
                url,
                headers={
                    "User-Agent":
                    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                    "Chrome/124 Safari/537.36"
                },
            )
            with urllib.request.urlopen(request, timeout=4) as response:
                page = response.read().decode("utf-8", errors="replace")

            if "google.com/search" in url:
                matches = re.findall(
                    r'<div[^>]*class="[^"]*(?:BNeawe|VwiC3|MBeuO)[^"]*"[^>]*>'
                    r'(.*?)</div>',
                    page,
                    re.DOTALL | re.IGNORECASE,
                )
                links = re.findall(
                    r'<a[^>]+href="/url\?q=(https?[^"&]+)',
                    page,
                    re.DOTALL | re.IGNORECASE,
                )
                for index, snippet in enumerate(matches[:limit]):
                    clean = re.sub(r"<[^>]+>", " ", snippet)
                    clean = html.unescape(re.sub(r"\s+", " ", clean)).strip()
                    if clean:
                        link = urllib.parse.unquote(links[index]) if index < len(links) else url
                        results.append({
                            "title": clean[:90],
                            "snippet": clean,
                            "url": link,
                        })
            else:
                blocks = re.findall(
                    r'class="result__a"[^>]*>(.*?)</a>'
                    r'.*?class="result__snippet"[^>]*>(.*?)</',
                    page,
                    re.DOTALL | re.IGNORECASE,
                )
                for title, snippet in blocks[:limit]:
                    title = html.unescape(re.sub(r"<[^>]+>", "", title)).strip()
                    snippet = html.unescape(re.sub(r"<[^>]+>", "", snippet)).strip()
                    if title or snippet:
                        results.append({
                            "title": title or "Web result",
                            "snippet": snippet or title,
                            "url": f"https://duckduckgo.com/?q={urllib.parse.quote(query)}",
                        })

            if len(results) >= limit:
                break
        except Exception:
            continue
    return results[:limit]

app = FastAPI(title="Insurance Assistant")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class ChatRequest(BaseModel):
    message: str


def general_answer(question: str) -> str:
    text = question.lower()
    local_answers = (
        (
            ("term life", "life insurance"),
            "Term life insurance provides cover for a fixed period. "
            "If the insured person dies during the term and the policy is "
            "valid, the nominee may receive the agreed sum assured, subject "
            "to policy terms and exclusions.",
        ),
        (
            ("health", "medical"),
            "Health insurance generally helps pay eligible hospitalization "
            "and medical costs. Check the sum insured, room-rent limit, "
            "deductible, copayment, waiting periods, network hospitals, "
            "treatment exclusions, and claim process.",
        ),
        (
            ("motor", "car insurance", "vehicle"),
            "Motor insurance generally covers third-party liability and "
            "selected vehicle damage or theft risks. Compare own-damage, "
            "third-party cover, deductibles, IDV, add-ons, and exclusions.",
        ),
        (
            ("claim", "file"),
            "To file a claim, notify the insurer promptly, preserve bills "
            "and evidence, complete the claim form, provide policy and identity "
            "documents, and follow the insurer's network-hospital or survey "
            "requirements. Coverage remains subject to policy wording.",
        ),
        (
            ("premium", "price"),
            "An insurance premium is the amount paid for cover. It can depend "
            "on cover level, age, risk profile, deductibles, add-ons, policy "
            "term, and insurer pricing. Exact premiums must be confirmed by "
            "the insurer.",
        ),
        (
            ("renewal", "grace"),
            "Renew insurance before it expires to keep cover active and reduce "
            "the risk of losing continuity benefits. Grace-period rules vary "
            "by insurer and policy, so review the exact policy terms.",
        ),
        (
            ("not covered", "exclusion"),
            "Exclusions are risks or costs the policy does not cover. Read the "
            "exclusion clause, waiting periods, limits, sub-limits, deductibles, "
            "and endorsements before relying on coverage.",
        ),
        (
            ("travel", "baggage"),
            "Travel insurance may cover selected medical emergencies, trip "
            "cancellation, baggage loss, delays, or evacuation risks. Limits "
            "and exclusions vary by destination and plan.",
        ),
        (
            ("home", "house"),
            "Home insurance may cover eligible property damage or theft "
            "depending on the policy. Review building and contents sums insured, "
            "natural-disaster cover, burglary terms, deductibles, and exclusions.",
        ),
        (
            ("business", "company"),
            "Business insurance can cover property, liability, employee risks, "
            "equipment, inventory, or interruption. Coverage depends on the "
            "selected package, limits, and policy wording.",
        ),
    )
    for keywords, answer in local_answers:
        if any(keyword in text for keyword in keywords):
            return answer

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return (
            "I can help with this topic, but live AI generation is not configured "
            "yet. Add OPENAI_API_KEY to the .env file to enable complete answers "
            f"for: {question}"
        )

    try:
        from langchain_openai import ChatOpenAI

        llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
        response = llm.invoke(
            "Answer the user's question in a concise, practical, and safe way. "
            "For insurance questions, explain general concepts but do not claim "
            "that a specific policy covers or excludes something. Recommend "
            "checking policy wording and the insurer.\n\n"
            f"Question: {question}"
        )
        return response.content
    except Exception as error:
        return (
            "I could not complete the live AI answer right now "
            f"({type(error).__name__}). Please try again."
        )


@app.get("/")
def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.post("/chat")
def chat(request: ChatRequest):
    question = request.message.strip()
    answer, sources, confidence = chatbot.answer(question)
    source_items = []
    for source, page in sources:
        snippet = ""
        for score, chunk in chatbot.retrieve(question, count=10):
            if chunk["source"] == source and chunk["page"] == page:
                snippet = chunk["text"][:500]
                break
        source_items.append({
            "file": source,
            "page": page,
            "snippet": snippet,
        })

    conversational = bool(re.match(
        r"^(?:hi|hello|hey|good\s+(?:morning|afternoon|evening)|thanks?|thank you|help|menu|topics)\b",
        question,
        re.IGNORECASE,
    ))
    should_search_web = not conversational
    if should_search_web:
        web_results = search_google(question, limit=3)
        if web_results:
            snippets = "\n\n".join(
                f"{index + 1}. {result['title']}\n{result['snippet']}"
                for index, result in enumerate(web_results)
            )
            answer = (
                f"{answer}\n\n"
                "Live web search also found:\n\n"
                f"{snippets}\n\n"
                "Please verify important insurance details with the insurer "
                "or regulator."
            )
            web_sources = [
                {
                    "file": result["title"] or "Web result",
                    "page": index + 1,
                    "snippet": result["snippet"],
                    "url": result["url"],
                    "kind": "web",
                }
                for index, result in enumerate(web_results)
            ]
            source_items.extend(web_sources)
            confidence = "medium"
        else:
            google_url = (
                "https://www.google.com/search?"
                + urllib.parse.urlencode({"q": question})
            )
            answer = general_answer(question)
            source_items.append({
                "file": "Google search",
                "page": 1,
                "snippet": f"Search Google for: {question}",
                "url": google_url,
                "kind": "web",
            })

    return {
        "answer": answer,
        "sources": source_items,
        "confidence": confidence,
    }


@app.get("/summary")
def pdf_summary():
    pdf_path = Insurance.PDF_FILE
    if not pdf_path.is_file():
        return {"topics": []}

    reader = Insurance.PdfReader(str(pdf_path))
    topics = []
    seen = set()
    for page_number, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        lines = [
            re.sub(r"\s+", " ", line).strip()
            for line in text.splitlines()
            if re.sub(r"\s+", " ", line).strip()
        ]
        if not lines:
            continue

        heading = next(
            (
                line for line in lines
                if re.match(r"^(?:Page\s*\d+:|Introduction to|[0-9]+\.\s)", line, re.I)
            ),
            lines[0],
        )
        heading = heading[:100]
        key = heading.lower()
        if key not in seen:
            seen.add(key)
            topics.append({
                "title": heading,
                "page": page_number,
                "note": " ".join(lines[:5])[:260],
            })

    return {"topics": topics[:12]}


@app.get("/categories")
def insurance_categories():
    return {
        "categories": [
            {
                "name": "Health insurance",
                "description": "Hospitalization, medical expenses, and preventive care.",
                "details": [
                    "Cashless hospitalization",
                    "Pre/post-hospitalization",
                    "Room-rent limits",
                    "Waiting periods",
                ],
            },
            {
                "name": "Life insurance",
                "description": "Income protection and long-term financial security.",
                "details": ["Term cover", "Endowment", "ULIP", "Pension plans"],
            },
            {
                "name": "Motor insurance",
                "description": "Financial protection for cars and motorcycles.",
                "details": ["Third-party cover", "Own-damage cover", "Zero depreciation", "Roadside assistance"],
            },
            {
                "name": "Travel insurance",
                "description": "Trip cancellation, baggage, and travel emergencies.",
                "details": ["Medical emergencies", "Trip delay", "Baggage loss", "Passport loss"],
            },
            {
                "name": "Home insurance",
                "description": "Coverage for property, contents, and related risks.",
                "details": ["Fire and natural disasters", "Burglary", "Personal liability", "Temporary accommodation"],
            },
            {
                "name": "Business insurance",
                "description": "Protection for assets, employees, liability, and operations.",
                "details": ["Property cover", "Public liability", "Employee cover", "Business interruption"],
            },
        ]
    }


@app.get("/dashboard")
def dashboard():
    pdf_files = list(UPLOAD_DIR.glob("*.pdf"))
    if Insurance.PDF_FILE.is_file():
        pdf_files.insert(0, Insurance.PDF_FILE)
    document_count = len({path.name for path in pdf_files})
    plan_count = len(insurance_plans()["plans"])
    return {
        "documentCount": document_count,
        "planCount": plan_count,
        "categoryCount": len(insurance_categories()["categories"]),
        "companies": 7,
        "priceStatus": "Indicative sample prices",
    }


@app.get("/plans")
def insurance_plans():
    return {
        "plans": [
            {
                "insurer": "HDFC ERGO",
                "name": "Optima Secure",
                "category": "Health",
                "type": "Individual & family",
                "summary": "Comprehensive health cover with restoration benefits.",
                "cover": "₹5 lakh",
                "price": 11850,
                "monthly": 988,
                "popular": True,
            },
            {
                "insurer": "Star Health",
                "name": "Health Optima",
                "category": "Health",
                "type": "Individual",
                "summary": "Hospitalization cover with optional wellness benefits.",
                "cover": "₹5 lakh",
                "price": 10640,
                "monthly": 887,
                "popular": True,
            },
            {
                "insurer": "LIC",
                "name": "Tech Term",
                "category": "Life",
                "type": "Term life",
                "summary": "Pure life protection for nominated dependants.",
                "cover": "₹1 crore",
                "price": 12400,
                "monthly": 1033,
                "popular": True,
            },
            {
                "insurer": "ICICI Prudential",
                "name": "iProtect Smart",
                "category": "Life",
                "type": "Term life",
                "summary": "Flexible term cover with optional premium payment modes.",
                "cover": "₹1 crore",
                "price": 13750,
                "monthly": 1146,
                "popular": False,
            },
            {
                "insurer": "ICICI Lombard",
                "name": "Motor Complete",
                "category": "Motor",
                "type": "Private vehicle",
                "summary": "Cover options for vehicle damage and third-party liability.",
                "cover": "Vehicle IDV",
                "price": 6890,
                "monthly": 574,
                "popular": True,
            },
            {
                "insurer": "TATA AIG",
                "name": "Travel Guard",
                "category": "Travel",
                "type": "Domestic & international",
                "summary": "Assistance for eligible trip, baggage, and medical emergencies.",
                "cover": "$50,000",
                "price": 2450,
                "monthly": 204,
                "popular": False,
            },
            {
                "insurer": "Bajaj Allianz",
                "name": "My Home Insurance",
                "category": "Home",
                "type": "Householder",
                "summary": "Protection for eligible property and household contents.",
                "cover": "₹25 lakh",
                "price": 3200,
                "monthly": 267,
                "popular": False,
            },
            {
                "insurer": "New India Assurance",
                "name": "SME Package",
                "category": "Business",
                "type": "SME package",
                "summary": "Cover options for property, liability, and business interruption.",
                "cover": "Custom",
                "price": 8750,
                "monthly": 729,
                "popular": False,
            },
        ]
    }


@app.get("/documents")
def documents():
    pdfs = []
    all_pdfs = list(UPLOAD_DIR.glob("*.pdf"))
    if Insurance.PDF_FILE.is_file():
        all_pdfs.insert(0, Insurance.PDF_FILE)

    for pdf_path in all_pdfs:
        reader = Insurance.PdfReader(str(pdf_path))
        pdfs.append({
            "name": pdf_path.name,
            "pages": len(reader.pages),
        })
    return {"documents": pdfs}


@app.post("/documents")
async def upload_document(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".pdf"):
        return {"error": "Only PDF files are supported."}

    safe_name = os.path.basename(file.filename)
    destination = UPLOAD_DIR / safe_name
    with destination.open("wb") as output:
        shutil.copyfileobj(file.file, output)

    global chatbot
    chatbot = create_chatbot()
    return {"message": f"{safe_name} uploaded and indexed.", "name": safe_name}


@app.delete("/documents/{name}")
def delete_document(name: str):
    safe_name = os.path.basename(name)
    if safe_name == Insurance.PDF_FILE.name:
        return {"error": "The default insurance PDF cannot be deleted."}

    destination = UPLOAD_DIR / safe_name
    if not destination.is_file():
        return {"error": "Document not found."}

    destination.unlink()
    global chatbot
    chatbot = create_chatbot()
    return {"message": f"{safe_name} removed."}
