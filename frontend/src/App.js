import React, { useState, useEffect } from "react";
import {
  uploadPDF,
  askQuestion,
  generateQAorMCQ,
  listBooks
} from "./api/api";

function App() {
  const [file, setFile] = useState(null);
  const [books, setBooks] = useState([]);
  const [selectedBook, setSelectedBook] = useState(null);
  const [chapters, setChapters] = useState([]);
  const [selectedChapter, setSelectedChapter] = useState("");
  const [mode, setMode] = useState("qa");
  const [numQuestions, setNumQuestions] = useState(10);
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState("");
  const [uploading, setUploading] = useState(false);
  const [loadingAnswer, setLoadingAnswer] = useState(false);

  useEffect(() => {
    fetchBooks();
  }, []);

  const fetchBooks = async () => {
    const data = await listBooks();
    setBooks(data);
  };

  const handleFileChange = (e) => setFile(e.target.files[0]);

  const handleUpload = async () => {
    if (!file) return;
    setUploading(true);
    try {
      const res = await uploadPDF(file, mode);
      fetchBooks();
      setSelectedBook(res.file_id);
      setChapters(res.chapters);
      setSelectedChapter(res.chapters[0] || "");
      setResult(res.generated_content);
    } catch (err) {
      alert("Upload failed: " + err.message);
    } finally {
      setUploading(false);
    }
  };

  const handleGenerate = async () => {
    if (!selectedBook) return;
    setLoadingAnswer(true);
    try {
      const res = await generateQAorMCQ({
        file_id: selectedBook,
        chapter: selectedChapter,
        mode,
        num_questions: Number(numQuestions),
      });
      setResult(res.answer);
    } catch (err) {
      alert("Generation failed: " + err.message);
    } finally {
      setLoadingAnswer(false);
    }
  };

  const handleAsk = async () => {
    if (!selectedBook || !question) return;
    setLoadingAnswer(true);
    try {
      const res = await askQuestion({
        file_id: selectedBook,
        mode: "ask",           // <--- important fix
        question,
        chapter: selectedChapter || undefined,
      });
      setResult(res.answer);
    } catch (err) {
      alert("Failed to get answer: " + err.message);
    } finally {
      setLoadingAnswer(false);
    }
  };

  return (
    <div style={{ fontFamily: "Arial, sans-serif", padding: "20px", maxWidth: "900px", margin: "0 auto" }}>
      <h1 style={{ textAlign: "center" }}>PDF RAG System</h1>

      {/* Upload Section */}
      <div style={{ margin: "20px 0", padding: "20px", border: "1px solid #ccc", borderRadius: "10px", background: "#f9f9f9" }}>
        <h2>Upload PDF</h2>
        <input type="file" accept=".pdf" onChange={handleFileChange} />
        <select value={mode} onChange={(e) => setMode(e.target.value)} style={{ marginLeft: "10px", padding: "5px" }}>
          <option value="qa">QA</option>
          <option value="mcq">MCQ</option>
        </select>
        <button
          onClick={handleUpload}
          style={{
            marginLeft: "10px",
            padding: "6px 12px",
            cursor: "pointer",
            borderRadius: "5px",
            border: "none",
            background: "#007bff",
            color: "#fff",
          }}
        >
          {uploading ? "Uploading..." : "Upload"}
        </button>
      </div>

      {/* Book & Chapter Selection */}
      {books.length > 0 && (
        <div style={{ margin: "20px 0", padding: "20px", border: "1px solid #ccc", borderRadius: "10px", background: "#f0f8ff" }}>
          <h2>Select Book & Chapter</h2>
          <select
            value={selectedBook || ""}
            onChange={(e) => {
              const bookId = e.target.value;
              setSelectedBook(bookId);
              const book = books.find(b => b.file_id === bookId);
              setChapters(book?.chapters || []);
              setSelectedChapter(book?.chapters[0] || "");
            }}
            style={{ marginRight: "10px", padding: "5px" }}
          >
            <option value="">-- Select Book --</option>
            {books.map((b) => (
  <option key={b.file_id} value={b.file_id}>
    {b.book_name} {/* Show original PDF name */}
  </option>
))}

          </select>

          <select
            value={selectedChapter || ""}
            onChange={(e) => setSelectedChapter(e.target.value)}
            style={{ marginRight: "10px", padding: "5px" }}
          >
            <option value="">-- Full Book --</option>
            {chapters.map((c, idx) => (
              <option key={idx} value={c}>{c}</option>
            ))}
          </select>

          <input
            type="number"
            value={numQuestions}
            min={1}
            max={50}
            onChange={(e) => setNumQuestions(e.target.value)}
            style={{ width: "60px", marginRight: "10px", padding: "5px" }}
          />

          <select
            value={mode}
            onChange={(e) => setMode(e.target.value)}
            style={{ marginRight: "10px", padding: "5px" }}
          >
            <option value="qa">QA</option>
            <option value="mcq">MCQ</option>
          </select>

          <button
            onClick={handleGenerate}
            style={{ padding: "6px 12px", cursor: "pointer", borderRadius: "5px", border: "none", background: "#28a745", color: "#fff" }}
          >
            {loadingAnswer ? "Generating..." : "Generate QA/MCQ"}
          </button>
        </div>
      )}

      {/* Ask Question Section */}
      {selectedBook && (
        <div style={{ margin: "20px 0", padding: "20px", border: "1px solid #ccc", borderRadius: "10px", background: "#fff3cd" }}>
          <h2>Ask Specific Question</h2>
          <input
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Type your question here..."
            style={{ width: "70%", marginRight: "10px", padding: "5px" }}
          />
          <button
            onClick={handleAsk}
            style={{ padding: "6px 12px", cursor: "pointer", borderRadius: "5px", border: "none", background: "#ffc107", color: "#000" }}
          >
            {loadingAnswer ? "Getting Answer..." : "Ask"}
          </button>
        </div>
      )}

      {/* Result Section */}
      {result && (
        <div style={{ margin: "20px 0", padding: "20px", border: "1px solid #ccc", borderRadius: "10px", background: "#e2e3e5", whiteSpace: "pre-wrap" }}>
          <h2>Result</h2>
          <p>{result}</p>
        </div>
      )}
    </div>
  );
}

export default App;
