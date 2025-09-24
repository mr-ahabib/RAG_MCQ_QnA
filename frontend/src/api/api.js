const API_BASE = "http://192.168.1.183:8000"; // change if your backend is hosted elsewhere

// Upload PDF
export const uploadPDF = async (file, mode = "qa") => {
  const formData = new FormData();
  formData.append("file", file);

  const res = await fetch(`${API_BASE}/upload-pdf/?mode=${mode}`, {
    method: "POST",
    body: formData
  });

  if (!res.ok) {
    const err = await res.json();
    throw new Error(err.detail || "Failed to upload PDF");
  }

  return await res.json();
};

// Generate QA/MCQ for a book and chapter
export const generateQAorMCQ = async ({ file_id, chapter, mode = "qa", num_questions = 10 }) => {
  const payload = {
    file_id,
    chapter: chapter || undefined,
    mode,
    num_questions
  };

  const res = await fetch(`${API_BASE}/ask-question/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  });

  if (!res.ok) {
    const err = await res.json();
    throw new Error(err.detail || "Failed to generate content");
  }

  return await res.json();
};

// Example for asking a specific question
export const askQuestion = async ({ file_id, mode, question, chapter, num_questions }) => {
  const res = await fetch("http://192.168.1.183:8000/ask-question/", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ file_id, mode, question, chapter, num_questions })
  });

  if (!res.ok) {
    const text = await res.text();  // log raw backend response
    throw new Error(`Failed to get answer: ${text}`);
  }

  return res.json();
};



// List all uploaded books with chapters
export const listBooks = async () => {
  const res = await fetch(`${API_BASE}/list-books/`);
  if (!res.ok) {
    const err = await res.json();
    throw new Error(err.detail || "Failed to fetch books");
  }
  return await res.json();
};
