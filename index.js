import "dotenv/config";
import express from "express";
import cors from "cors";
import multer from "multer";

const PORT = process.env.PORT || 4000;
const RAG_URL = process.env.RAG_URL || "http://localhost:8000";
const app = express();
const upload = multer({ storage: multer.memoryStorage(), limits: { fileSize: 25 * 1024 * 1024 } });

app.use(cors({ origin: process.env.CLIENT_ORIGIN || "http://localhost:5173" }));
app.use(express.json({ limit: "20kb" }));

// Forward a request to the Python RAG service and relay status + JSON body.
async function forward(res, path, options = {}) {
  try {
    const r = await fetch(`${RAG_URL}${path}`, options);
    const body = await r.json().catch(() => ({}));
    res.status(r.status).json(body);
  } catch {
    res.status(503).json({ detail: "RAG service is unreachable. Is it running on " + RAG_URL + "?" });
  }
}

app.get("/api/health", (_req, res) => res.json({ status: "ok" }));

app.get("/api/documents", (_req, res) => forward(res, "/documents"));

app.post("/api/documents", upload.single("file"), (req, res) => {
  if (!req.file) return res.status(400).json({ detail: "No file uploaded." });
  if (req.file.mimetype !== "application/pdf") return res.status(400).json({ detail: "Only PDF files are supported." });
  const form = new FormData();
  form.append("file", new Blob([req.file.buffer], { type: "application/pdf" }), req.file.originalname);
  forward(res, "/documents", { method: "POST", body: form });
});

app.delete("/api/documents/:id", (req, res) =>
  forward(res, `/documents/${encodeURIComponent(req.params.id)}`, { method: "DELETE" })
);

app.post("/api/ask", (req, res) => {
  const { question, doc_id } = req.body || {};
  if (typeof question !== "string" || question.trim().length < 3) {
    return res.status(400).json({ detail: "Please enter a question." });
  }
  forward(res, "/ask", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question: question.trim().slice(0, 1000), doc_id: doc_id || null }),
  });
});

// Multer / generic error handler
app.use((err, _req, res, _next) => {
  const status = err.code === "LIMIT_FILE_SIZE" ? 413 : 500;
  res.status(status).json({ detail: status === 413 ? "File too large (max 25 MB)." : "Server error." });
});

app.listen(PORT, () => console.log(`FinSight API on http://localhost:${PORT} -> ${RAG_URL}`));
