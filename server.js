import fetch from "node-fetch";
import express from "express";
import cors from "cors";
import path from "path";
import { fileURLToPath } from "url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const app = express();
const PORT = 4000;


const PY_API = "http:// 10.20.76.142:8000";

app.use(cors());
app.use(express.json());
app.use(express.static(__dirname));

app.get("/api/books", async (req, res) => {
  const page = req.query.page || 1;
  const search = req.query.q || "";

  const url = search
    ? `https://gutendex.com/books/?search=${encodeURIComponent(search)}`
    : `https://gutendex.com/books/?page=${page}`;

  try {
    const response = await fetch(url);
    const data = await response.json();

    const items = data.results.map((book) => ({
      id: book.id,
      title: book.title,
      author: book.authors[0]?.name || "Unknown",
      coverImageUrl: book.formats["image/jpeg"],
      fileUrl:
        book.formats["text/html"] ||
        book.formats["application/epub+zip"] ||
        book.formats["text/plain"],
      description: "A Project Gutenberg book",
      year: "Public Domain",
    }));

    res.json({
      page: Number(page),
      total: data.count,
      totalPages: Math.ceil(data.count / 32),
      data: items,
    });
  } catch (err) {
    console.error("Books list error:", err);
    res.status(500).json({ error: "Failed to fetch Gutenberg books" });
  }
});


app.get("/api/books/:id", async (req, res) => {
  const id = req.params.id;

  try {
    const response = await fetch(`https://gutendex.com/books/${id}`);
    if (!response.ok) return res.status(404).json({ error: "Book not found" });

    const book = await response.json();

    res.json({
      id: book.id,
      title: book.title,
      author: book.authors[0]?.name || "Unknown",
      coverImageUrl: book.formats["image/jpeg"],
      fileUrl:
        book.formats["text/html"] ||
        book.formats["application/epub+zip"] ||
        book.formats["text/plain"],
      description: "A Project Gutenberg book",
      year: "Public Domain",
    });
  } catch (err) {
    console.error("Single book load error:", err);
    res.status(500).json({ error: "Failed to load book" });
  }
});


app.get("/api/books/:id/recommendations", async (req, res) => {
  const id = req.params.id;
  const topn = req.query.topn || 6;

  try {
     const url = `${PY_API}/recommend?book_id=${id}&topn=${topn}`;
    console.log("Calling Python:", url);

    const response = await fetch(url);

    
    const text = await response.text();

    if (!response.ok) {
      console.log("Python error:", response.status, text);

      return res.status(500).json({
        error: "Recommender service failed",
        python_status: response.status,
        python_response: text,
      });
    }

    
    const data = JSON.parse(text);
    res.json(data);
  } catch (err) {
    console.error("Recommendation error:", err);
    res.status(500).json({
      error: "Recommender service error",
      details: String(err),
    });
  }
});

app.listen(PORT, "0.0.0.0", () => {
  console.log(`Node API running on http://10.20.76.142:${PORT}`);
  console.log(` Python recommender should be running at ${PY_API}`);
  
});

