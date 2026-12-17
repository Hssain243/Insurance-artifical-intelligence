import os
import re
import time
from pathlib import Path

from dotenv import load_dotenv
from pypdf import PdfReader
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


BASE_DIR = Path(__file__).resolve().parent
PDF_FOLDER = BASE_DIR / "insurance_documents"
PDF_FILE = BASE_DIR / "insurance.pdf"

NOT_FOUND = (
    "I could not find this information in the available insurance "
    "documents."
)


def chunk_text(text, source, page, words_per_chunk=350, overlap=50):
    words = text.split()
    chunks = []
    for start in range(0, len(words), words_per_chunk - overlap):
        chunk_words = words[start:start + words_per_chunk]
        if not chunk_words:
            break
        chunks.append({
            "text": " ".join(chunk_words),
            "source": source,
            "page": page,
        })
        if start + words_per_chunk >= len(words):
            break
    return chunks


def load_pdf_pages():
    pdf_paths = []

    if PDF_FOLDER.is_dir():
        pdf_paths.extend(sorted(PDF_FOLDER.glob("*.pdf")))
    if PDF_FILE.is_file():
        pdf_paths.append(PDF_FILE)

    if not pdf_paths:
        raise FileNotFoundError(
            f"No PDF found. Place PDFs in {PDF_FOLDER} or add {PDF_FILE}"
        )

    chunks = []
    page_count = 0
    for pdf_path in pdf_paths:
        reader = PdfReader(str(pdf_path))
        for page_number, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""
            page_count += 1
            if text:
                chunks.extend(
                    chunk_text(text, pdf_path.name, page_number)
                )

    if not chunks:
        raise ValueError("The PDF files contain no readable text.")

    print(f"Loaded {page_count} PDF pages and created {len(chunks)} chunks.")
    return chunks


class InsuranceChatbot:
    def __init__(self, chunks):
        self.pages = chunks
        self.history = []
        self.vectorizer = TfidfVectorizer(
            lowercase=True,
            stop_words="english",
            ngram_range=(1, 2),
        )
        self.matrix = self.vectorizer.fit_transform(
            chunk["text"] for chunk in chunks
        )
        self.llm = None

        api_key = os.getenv("OPENAI_API_KEY")
        if api_key:
            try:
                from langchain_core.prompts import ChatPromptTemplate
                from langchain_openai import ChatOpenAI

                self.llm = ChatOpenAI(
                    model="gpt-4o-mini",
                    temperature=0,
                )
                self.prompt = ChatPromptTemplate.from_messages([
                    (
                        "system",
                        "Answer the user's insurance question using ONLY this "
                        "PDF context. If the requested information is absent, "
                        "say exactly: "
                        "\"I could not find this information in the available "
                        "insurance documents.\" Keep the answer concise and "
                        "recommend contacting the insurer for official "
                        "confirmation. Do not invent policy details.\n\n"
                        "Recent conversation:\n{history}\n\n"
                        "Context:\n{context}",
                    ),
                    ("human", "{question}"),
                ])
                print("OpenAI mode enabled.")
            except Exception as error:
                print(f"OpenAI unavailable; using local PDF mode ({error}).")

        if self.llm is None:
            print("Local PDF mode enabled.")

    def retrieve(self, question, count=3):
        query_text = question
        if self.history:
            recent = " ".join(
                turn["question"] for turn in self.history[-3:]
            )
            if re.search(
                r"\b(it|this|that|they|them|my|mine|wife|husband|family)\b",
                question,
                re.IGNORECASE,
            ):
                query_text = f"{recent} {question}"

        query = self.vectorizer.transform([query_text])
        scores = cosine_similarity(query, self.matrix)[0]
        ranked = sorted(
            range(len(scores)),
            key=lambda index: scores[index],
            reverse=True,
        )

        results = []
        for index in ranked[:count]:
            if scores[index] > 0:
                results.append((float(scores[index]), self.pages[index]))
        return results

    def answer(self, question):
        normalized = " ".join(question.lower().strip().split())

        greeting_match = re.match(
            r"^(?:hi|hello|hey|good\s+(?:morning|afternoon|evening))"
            r"(?:[\s,!?.]+)(.*)$",
            normalized,
            re.IGNORECASE,
        )
        greeting_only = re.fullmatch(
            r"(?:hi|hello|hey|good\s+(?:morning|afternoon|evening))[!?.]*",
            normalized,
            re.IGNORECASE,
        )

        if greeting_only:
            answer = (
                "Hello! I can answer questions about insurance topics and "
                "other subjects covered in the uploaded PDF."
            )
            self.history.append({"question": question, "answer": answer})
            return answer, [], "medium"

        if greeting_match:
            remainder = greeting_match.group(1).strip(" ,!?")
            if remainder and remainder not in {
                "there", "how are you", "how are you doing",
            }:
                question = remainder
                normalized = remainder.lower()

        if normalized in {"thanks", "thank you", "thanks a lot"}:
            answer = "You're welcome! Ask me another question."
            self.history.append({"question": question, "answer": answer})
            return answer, [], "medium"

        if normalized in {"help", "menu", "topics", "what can you do"}:
            answer = (
                "I can answer questions from the PDF about health, motor, "
                "life, travel, home, and general insurance topics."
            )
            self.history.append({"question": question, "answer": answer})
            return answer, [], "medium"

        results = self.retrieve(question)
        if not results:
            answer = (
                "I do not have a matching answer in the PDF. "
                "Please rephrase the question or upload a relevant document."
            )
            self.history.append({"question": question, "answer": answer})
            return answer, [], "low"

        context = "\n\n".join(
            f"[{page['source']} - Page {page['page']}]\n{page['text']}"
            for _, page in results
        )

        first_score, first_page = results[0]

        if self.llm is not None:
            history_text = "\n".join(
                f"User: {turn['question']}\nAssistant: {turn['answer']}"
                for turn in self.history[-6:]
            )
            for attempt in range(3):
                try:
                    response = self.prompt | self.llm
                    answer = response.invoke({
                        "context": context,
                        "history": history_text or "No previous turns.",
                        "question": question,
                    }).content
                    break
                except Exception as error:
                    if attempt == 2:
                        print(f"OpenAI request failed ({error}).")
                    else:
                        time.sleep(0.5 * (attempt + 1))
            else:
                answer = None

        else:
            answer = None

        sources = [
            (page["source"], page["page"])
            for _, page in results
        ]
        sources = list(dict.fromkeys(sources))

        if first_score < 0.05:
            answer = (
                "I could not find a close match in the PDF. Please rephrase "
                "the question or choose one of the PDF topics."
            )
            sources = []
            confidence = "low"
        elif answer is None:
            answer = first_page["text"]
            if len(answer) > 900:
                answer = answer[:900].rstrip() + "..."
            confidence = "high" if first_score >= 0.18 else "medium"
        else:
            confidence = "high" if first_score >= 0.18 else "medium"

        self.history.append({"question": question, "answer": answer})
        if len(self.history) > 6:
            del self.history[:-6]
        return answer, sources, confidence

    def sources(self, question, count=3):
        return [
            (page["source"], page["page"])
            for _, page in self.retrieve(question, count)
        ]


def print_help():
    print(
        "\nAsk about health, motor, life, travel, home, or general "
        "insurance topics covered in the PDF."
    )
    print(
        "For insurance questions, the chatbot will answer only if the "
        "PDF contains the information."
    )


def main():
    load_dotenv(BASE_DIR / ".env")

    print("\n================================")
    print(" INSURANCE CHATBOT - PDF SEARCH")
    print("================================")

    try:
        pages = load_pdf_pages()
        chatbot = InsuranceChatbot(pages)
    except Exception as error:
        print(f"Error: {error}")
        return

    print_help()
    print("Type 'exit' or 'quit' to close.\n")

    while True:
        try:
            question = input("YOU: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nThank you for using the insurance chatbot!")
            break

        if question.lower() in {"exit", "quit"}:
            print("Thank you for using the insurance chatbot!")
            break
        if not question:
            continue

        try:
            answer, sources, confidence = chatbot.answer(question)
            print(f"\nBOT: {answer}")
            if sources:
                print("\nSOURCES:")
                for source, page in dict.fromkeys(sources):
                    print(f"- {source} | Page: {page}")
            print(f"CONFIDENCE: {confidence.upper()}")
            print()
        except Exception as error:
            print(f"\nError: {error}")


if __name__ == "__main__":
    main()
