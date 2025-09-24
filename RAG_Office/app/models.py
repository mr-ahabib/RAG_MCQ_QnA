from dataclasses import dataclass
from typing import List, Optional, Tuple


@dataclass
class Chunk: 
    id: int
    page: int
    text: str
    n_words: int
    n_chars: int
    chapter: str = "Full Book"  # default to full book if no chapter info


@dataclass
class Retrieval:
    chunk: Chunk
    distance: float

class RAGState:
    def __init__(self):
        self.index = None
        self.chunks: Optional[List[Chunk]] = None
        self.pages: Optional[List[str]] = None
        self.chapters: Optional[List[Tuple[str, int]]] = None  # list of (chapter_name, start_page)
        self.embedder = None
        self.llm = None

# Singleton state object
rag_state = RAGState()
