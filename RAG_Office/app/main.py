import os
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.params import Query
from fastapi.middleware.cors import CORSMiddleware
from typing import Dict
from dotenv import load_dotenv
from .models import Retrieval
from . import rag
from .models import rag_state
from .schemas import PDFUploadResponse, QuestionRequest, QuestionResponse
from .utils import save_uploaded_file, generate_file_id

# FastAPI app
app = FastAPI(title="PDF RAG System", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory storage for uploaded books
file_states: Dict[str, Dict] = {}

@app.on_event("startup")
async def startup_event():
    load_dotenv()
    rag.initialize_models()


@app.post("/upload-pdf/", response_model=PDFUploadResponse)
async def upload_pdf(
    file: UploadFile = File(...), 
    mode: str = Query("qa", enum=["qa", "mcq"])
):
    if not file.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")
    
    file_id = generate_file_id()
    file_path = await save_uploaded_file(file, file_id)
    
    try:
        pages = rag.extract_pages(file_path)
        chapters = rag.extract_chapters(pages)
        chunks = rag.chunk_pages(pages, chapters)
        index, _ = rag.build_index(chunks)
        
        # Generate initial content (first 10 questions for full book)
        generated = rag.generate_content(chunks, mode=mode, chapter=None, num_questions=10)
        
        file_states[file_id] = {
            "index": index,
            "chunks": chunks,
            "pages": pages,
            "chapters": chapters,
            "mode": mode,
            "filename": file.filename
        }
        
        return PDFUploadResponse(
            message=f"PDF '{file.filename}' loaded and indexed successfully! Generated {mode.upper()} content.",
            generated_content=generated,   
            file_id=file_id,
            chapters=[c[0] for c in chapters],
            book_name=file.filename
        )
    
    except Exception as e:
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(status_code=500, detail=f"Error processing PDF: {str(e)}")


@app.post("/ask-question/", response_model=QuestionResponse)
async def ask_question(request: QuestionRequest):
    if request.file_id not in file_states:
        raise HTTPException(status_code=404, detail="File not found. Please upload a PDF first.")

    state = file_states[request.file_id]

    if request.mode == "ask" and not request.question:
        raise HTTPException(status_code=400, detail="Question field is required for 'ask' mode.")

    # Filter chunks by chapter if specified
    query_chunks = (
        [c for c in state["chunks"] if c.chapter == request.chapter]
        if request.chapter else state["chunks"]
    )

    if not query_chunks:
        raise HTTPException(status_code=400, detail=f"No content found for chapter '{request.chapter}'")

    if request.mode == "ask":
        # Wrap chunks into Retrieval objects with dummy distance
        rets = [Retrieval(chunk=c, distance=1.0) for c in query_chunks]
        answer = rag.answer_with_rag(request.question, rets)
    else:
        answer = rag.generate_content(
            query_chunks,
            mode=request.mode,
            chapter=request.chapter,
            num_questions=request.num_questions
        )

    return QuestionResponse(answer=answer)


@app.get("/list-books/")
async def list_books():
    return [
        {
            "file_id": fid,
            "book_name": state.get("filename", "Unknown PDF"),  # <-- use filename
            "chapters": [c[0] for c in state["chapters"]]
        } 
        for fid, state in file_states.items()
    ]


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "models_loaded": rag_state.embedder is not None and rag_state.llm is not None
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
