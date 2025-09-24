import os
import re
import numpy as np
import faiss
import PyPDF2
from typing import List, Tuple
from sentence_transformers import SentenceTransformer
from groq import Groq

from .models import Chunk, Retrieval, rag_state
from .utils import clean_text


def initialize_models():
    if rag_state.embedder is None:
        rag_state.embedder = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
    if rag_state.llm is None:
        groq_api_key = os.getenv("GROQ_API_KEY")
        if not groq_api_key:
            raise ValueError("GROQ_API_KEY not found. Please set it in your environment.")
        rag_state.llm = Groq(api_key=groq_api_key)


def safe_truncate(text: str, max_chars=3000) -> str:
    return text[:max_chars]


def extract_pages(pdf_path: str) -> List[str]:
    pages = []
    with open(pdf_path, "rb") as f:
        reader = PyPDF2.PdfReader(f)
        for page in reader.pages:
            try:
                txt = page.extract_text() or ""
            except Exception:
                txt = ""
            pages.append(clean_text(txt))
    return pages

def extract_chapters(pages: List[str]) -> List[Tuple[str, int]]:
    chapters = []
    chapter_regex = re.compile(r"(?:Chapter|CHAPTER|CH)\s*\d+\s*[:\-–]?\s*(.+)", flags=re.IGNORECASE)
    for i, page in enumerate(pages):
        for line in page.split("\n"):
            match = chapter_regex.match(line.strip())
            if match:
                chapters.append((match.group(1).strip(), i))
                break
    return chapters

def chunk_pages(pages: List[str], chapters: List[Tuple[str,int]], chunk_size=180, overlap=30) -> List[Chunk]:
    chunks, cid = [], 0
    chapter_idx = 0
    for p_idx, page in enumerate(pages):
        while chapter_idx + 1 < len(chapters) and p_idx >= chapters[chapter_idx+1][1]:
            chapter_idx += 1
        chapter_name = chapters[chapter_idx][0] if chapters else "Full Book"
        words = page.split()
        if not words:
            continue
        for i in range(0, len(words), chunk_size - overlap):
            window = words[i:i + chunk_size]
            text = " ".join(window)
            if not text:
                continue
            chunks.append(Chunk(cid, p_idx + 1, text, len(window), len(text), chapter=chapter_name))
            cid += 1
    return chunks

def build_index(chunks: List[Chunk]) -> Tuple[faiss.IndexFlatIP, np.ndarray]:
    texts = [c.text for c in chunks]
    embeddings = rag_state.embedder.encode(
        texts,
        convert_to_numpy=True,
        normalize_embeddings=True,
        batch_size=8,
        show_progress_bar=True
    ).astype("float32")
    d = embeddings.shape[1]
    index = faiss.IndexFlatIP(d)
    index.add(embeddings)
    return index, embeddings


def groq_generate(prompt: str, max_tokens=250, temperature=0.2, model="gemma2-9b-it") -> str:
    client = rag_state.llm
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": "You are a helpful AI assistant."},
            {"role": "user", "content": prompt},
        ],
        max_tokens=max_tokens,
        temperature=temperature,
    )
    return response.choices[0].message.content.strip()


def generate_content(
    chunks: List[Chunk],
    mode: str = "qa",
    chapter: str = None,
    num_questions: int = 10,
    question: str = None
) -> str:
    """
    mode:
        qa  -> generate multiple Q&A
        mcq -> generate multiple MCQs
        ask -> generate answer to user-provided question
    """
    if chapter:
        filtered_chunks = [c for c in chunks if c.chapter == chapter]
        if not filtered_chunks:
            return f"No content found for chapter '{chapter}'."
    else:
        filtered_chunks = chunks

    sample_text = "\n".join(c.text for c in filtered_chunks[:5])
    sample_text = safe_truncate(sample_text, max_chars=3000)

    if mode == "qa":
        prompt = f"""Generate {num_questions} question and answer pairs strictly from the following text.
Do NOT invent anything beyond this text.

Text:
{sample_text}

Respond ONLY in this format:
""" + "\n".join([f"Q{i+1}: ...\nA{i+1}: ..." for i in range(num_questions)])

    elif mode == "mcq":
        prompt = f"""Generate {num_questions} multiple choice questions (MCQs) strictly from the following text.
Each question should have 4 options (A-D). Only one option must be correct. Mark the correct answer clearly with (Correct).

Text:
{sample_text}

Respond ONLY in this format:
""" + "\n\n".join([f"Q{i+1}: ...\nA) ...\nB) ...\nC) ...\nD) ...\nAnswer: (Correct: X)" for i in range(num_questions)])

    elif mode == "ask":
        if not question:
            return "No question provided for mode='ask'."
        # Retrieve top 3 relevant chunks
        rets = retrieve(question, rag_state.index, filtered_chunks, k=3)
        prompt = f"""Based only on the retrieved context below, answer the question.
Do not add extra details beyond the context.

Context:
{''.join([r.chunk.text for r in rets])}

Question: {question}

Answer:"""

    else:
        return "Invalid mode. Use 'qa', 'mcq', or 'ask'."

    return groq_generate(prompt, max_tokens=800, temperature=0.2)


def retrieve(query: str, index, chunks: List[Chunk], k=3) -> List[Retrieval]:
    q = rag_state.embedder.encode(
        [query],
        convert_to_numpy=True,
        normalize_embeddings=True
    ).astype("float32")
    D, I = index.search(q, min(k, len(chunks)))
    rets = []
    for idx, dist in zip(I[0], D[0]):
        if idx < 0:
            continue
        rets.append(Retrieval(chunks[idx], float(dist)))
    return rets

def answer_with_rag(query: str, rets: List[Retrieval], max_chars: int = 3000) -> str:
    """
    Generate answer to a question using retrieved chunks.
    - rets: list of Retrieval objects
    - max_chars: maximum characters to send to LLM
    """
    # Take the top-k most relevant chunks
    ctx = ""
    for r in rets:
        addition = f"[p{r.chunk.page}] {r.chunk.text}\n\n"
        if len(ctx) + len(addition) > max_chars:
            break
        ctx += addition

    prompt = f"""Based only on the retrieved context below, answer the question.
You are a helpful RAG assistant.
Do not add any information beyond the context.

Context:
{ctx}

Question: {query}

Answer:"""

    return groq_generate(prompt, max_tokens=250, temperature=0.2)

