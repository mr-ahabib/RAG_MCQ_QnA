from pydantic import BaseModel
from typing import List, Optional

class PDFUploadResponse(BaseModel):
    message: str
    generated_content: str
    file_id: str
    chapters: List[str]
    book_name: Optional[str] = None  # Optional: store actual uploaded book name

class QuestionRequest(BaseModel):
    file_id: str
    mode: str  # 'qa', 'mcq', or 'ask'
    question: Optional[str] = None  # Required only if mode=='ask'
    chapter: Optional[str] = None   # Optional: generate for specific chapter
    num_questions: Optional[int] = 10  # Used for qa/mcq, ignored for 'ask'

class QuestionResponse(BaseModel):
    answer: str
