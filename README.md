# Coverly Insurance Assistant

Coverly is a Python-based insurance information website and chatbot. It combines PDF document retrieval, a responsive insurance plan marketplace, document management, category browsing, and optional live web/AI assistance.

## Features

- Responsive insurance website with desktop and mobile layouts
- Insurance categories:
  - Health
  - Life
  - Motor
  - Travel
  - Home
  - Business
- Monthly and yearly plan comparisons
- Indicative prices from several insurance companies
- PDF upload and delete management
- PDF page and source references
- PDF overview and short topic notes
- Chatbot greetings, suggestions, and general insurance answers
- Live web-search fallback
- Optional OpenAI answer generation
- Light and dark themes
- Dashboard and browser navigation with Back controls

## Project Structure

```text
Insurance/
├── app.py                  # FastAPI web server and API routes
├── Insurance.py            # PDF loading and chatbot logic
├── insurance.pdf           # Default knowledge document
├── README.md
├── static/
│   ├── index.html          # Website interface
│   ├── styles.css          # Website styling
│   └── app.js              # Frontend interactions
└── insurance_documents/    # Uploaded PDF files
```

## Requirements

- Python 3.10 or newer
- Internet access for live web fallback or OpenAI
- Optional: an OpenAI API key

## Installation

From the project directory:

```bash
python3 -m pip install -r requirements.txt
```

Optional environment setup:

```bash
cp .env.example .env
```

Add an API key to `.env` only if OpenAI answer generation is needed:

```text
OPENAI_API_KEY=your-api-key
```

## Run the Website

```bash
python3 -m uvicorn app:app --host 127.0.0.1 --port 8000
```

Open:

```text
http://127.0.0.1:8000
```

## Run the Command-Line Chatbot

```bash
python3 Insurance.py
```

Type `exit` or `quit` to close the chatbot.

## API Routes

| Method | Route | Purpose |
|---|---|---|
| GET | `/` | Insurance website |
| POST | `/chat` | Send a chatbot question |
| GET | `/plans` | Get insurance plan catalog |
| GET | `/categories` | Get insurance category details |
| GET | `/summary` | Get short notes from the PDF |
| GET | `/dashboard` | Get dashboard counts |
| GET | `/documents` | List PDF documents |
| POST | `/documents` | Upload and index a PDF |
| DELETE | `/documents/{name}` | Remove an uploaded PDF |

## Important Notes

- Plan names and prices shown by the website are demonstration data.
- Prices are not live quotes and can change based on age, location, coverage, insurer, add-ons, and policy terms.
- Users should verify premiums and coverage with the insurer or authorized representative.
- General chatbot answers must not be treated as policy approval or legal advice.

## GitHub

Repository:

```text
https://github.com/Hssain243/Insurance-artifical-intelligence
```
