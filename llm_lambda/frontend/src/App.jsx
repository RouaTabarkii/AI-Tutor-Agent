import { useState, useEffect, useRef } from "react";
import ReactMarkdown from "react-markdown";
import { uploadPdf, sendMessage } from "./api";
import "./App.css";

// Extrait le JSON d'un quiz même s'il y a du texte avant ou après
function parseQuiz(text) {
  const start = text.indexOf("{");
  const end = text.lastIndexOf("}");
  if (start === -1 || end === -1 || end < start) return null;

  try {
    const data = JSON.parse(text.slice(start, end + 1));
    return Array.isArray(data.questions) ? data : null;
  } catch {
    return null;
  }
}

// Index de la bonne réponse, que "answer" soit "B" ou le texte de l'option
function correctIndex(q) {
  const a = String(q.answer).trim();
  if (/^[A-Da-d]$/.test(a)) return a.toUpperCase().charCodeAt(0) - 65;
  return q.options.findIndex((o) => o.trim() === a || o.trim().startsWith(a));
}

export default function App() {
  const [messages, setMessages] = useState([]);
  const [fileName, setFileName] = useState(null);
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState(null);
  const [input, setInput] = useState("");
  const [picked, setPicked] = useState({}); // { "msg-question": indexChoisi }
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  async function handleUpload(file) {
    setError(null);
    setUploading(true);
    try {
      const data = await uploadPdf(file);
      setFileName(data.file_name);
      setMessages([]);
      setPicked({});
    } catch (e) {
      setError(e.message);
    } finally {
      setUploading(false);
    }
  }

  async function handleSubmit(e) {
    e.preventDefault();
    const text = input.trim();
    if (!text || loading || !fileName) return;
    setInput("");
    setError(null);
    setMessages((m) => [...m, { role: "user", content: text }]);
    setLoading(true);
    try {
      const data = await sendMessage(fileName, text);
      setMessages((m) => [...m, { role: "assistant", content: data.response }]);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  function clearChat() {
    setMessages([]);
    setPicked({});
  }

  function renderQuiz(quiz, msgIndex) {
    return quiz.questions.map((q, i) => {
      const key = `${msgIndex}-${i}`;
      const good = correctIndex(q);
      const answered = picked[key] !== undefined;
      return (
        <div key={key} className="quiz-q">
          <p><strong>{i + 1}. {q.question}</strong></p>
          {q.options.map((opt, j) => {
            let cls = "quiz-opt";
            if (answered && j === good) cls += " good";
            else if (answered && j === picked[key]) cls += " bad";
            return (
              <button
                key={j}
                className={cls}
                disabled={answered}
                onClick={() => setPicked((p) => ({ ...p, [key]: j }))}
              >
                {opt}
              </button>
            );
          })}
          {answered && <p className="explain">{q.explanation}</p>}
        </div>
      );
    });
  }

  return (
    <div className="app">
      <aside className="sidebar">
        <h2>📚 Ton cours</h2>

        <label
          htmlFor="pdf-input"
          className={`upload-btn ${uploading ? "disabled" : ""}`}
        >
          {uploading ? "Import en cours…" : "Choisir un PDF"}
        </label>
        <input
          id="pdf-input"
          className="file-input"
          type="file"
          accept="application/pdf"
          disabled={uploading}
          onChange={(e) => {
            const file = e.target.files[0];
            if (file) handleUpload(file);
            e.target.value = "";
          }}
        />

        {fileName ? (
          <p className="success">✓ {fileName}</p>
        ) : (
          <p className="info">Aucun document chargé.</p>
        )}

        <button className="secondary" onClick={clearChat}>
          Effacer la conversation
        </button>
      </aside>

      <main className="chat">
        <h1>Your AI Tutor</h1>
        <p className="info">Pose des questions sur ton document de cours.</p>

        <div className="messages">
          {messages.length === 0 && !loading && (
            <div className="empty">
              {fileName
                ? "Pose ta première question 👇"
                : "Commence par choisir un PDF à gauche."}
            </div>
          )}

          {messages.map((m, i) => {
            const quiz = m.role === "assistant" ? parseQuiz(m.content) : null;
            return (
              <div key={i} className={`bubble ${m.role}`}>
                {quiz ? renderQuiz(quiz, i) : <ReactMarkdown>{m.content}</ReactMarkdown>}
              </div>
            );
          })}
          {loading && <div className="bubble assistant">Le tuteur réfléchit…</div>}
          <div ref={bottomRef} />
        </div>

        {error && <p className="error">{error}</p>}

        <form className="input-row" onSubmit={handleSubmit}>
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={fileName ? "Écris ta question ici..." : "Upload d'abord un PDF"}
            disabled={!fileName || loading}
          />
          <button type="submit" disabled={!fileName || loading || !input.trim()}>
            Envoyer
          </button>
        </form>
      </main>
    </div>
  );
}