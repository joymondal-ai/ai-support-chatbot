"""Load documents, split them into chunks and search them with BM25.

BM25 is the classic keyword-ranking algorithm behind most search engines. It needs no
embedding API, no vector database and no GPU, and for a company FAQ / policy / product
knowledge base of up to a few thousand pages it is fast and accurate. Swap in embeddings
later if you need semantic search across very large or multilingual corpora.
"""

import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

SUPPORTED = {".md", ".txt", ".pdf"}
CHUNK_CHARS = 900

_STOPWORDS = set(
    "a an and are as at be but by can do does for from has have how i if in is it its me my "
    "of on or our so that the their them there these they this to was we what when where which "
    "who why will with you your yours am been being did i'm im".split()
)


def tokenize(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return [_stem(w) for w in words if w not in _STOPWORDS]


def _stem(word: str) -> str:
    # Light suffix stripping so "cancelling", "cancelled" and "cancel" match.
    for suffix in ("ing", "ed", "es", "s"):
        if len(word) > len(suffix) + 2 and word.endswith(suffix):
            return word[: -len(suffix)]
    return word


@dataclass
class Chunk:
    source: str
    heading: str
    text: str


def _read(path: Path) -> str:
    if path.suffix.lower() == ".pdf":
        from pypdf import PdfReader

        return "\n\n".join(page.extract_text() or "" for page in PdfReader(str(path)).pages)
    return path.read_text(encoding="utf-8", errors="ignore")


def split_document(source: str, text: str) -> list[Chunk]:
    """Split on markdown headings, then pack paragraphs into ~CHUNK_CHARS chunks."""
    chunks: list[Chunk] = []
    heading = ""
    buffer: list[str] = []

    def flush() -> None:
        body = "\n\n".join(buffer).strip()
        if body:
            chunks.append(Chunk(source=source, heading=heading, text=body))
        buffer.clear()

    for block in re.split(r"\n\s*\n", text):
        block = block.strip()
        if not block:
            continue
        match = re.match(r"^#{1,6}\s+(.*)", block)
        if match:
            flush()
            heading = match.group(1).strip()
            block = block[match.end():].strip()
            if not block:
                continue
        if sum(len(b) for b in buffer) + len(block) > CHUNK_CHARS:
            flush()
        buffer.append(block)
    flush()
    return chunks


class KnowledgeBase:
    def __init__(self, k1: float = 1.5, b: float = 0.75) -> None:
        self.k1, self.b = k1, b
        self.chunks: list[Chunk] = []
        self._tf: list[Counter] = []
        self._df: Counter = Counter()
        self._avg_len = 0.0

    def load_dir(self, directory: str) -> "KnowledgeBase":
        base = Path(directory)
        files = sorted(p for p in base.rglob("*") if p.suffix.lower() in SUPPORTED)
        chunks: list[Chunk] = []
        for path in files:
            chunks.extend(split_document(path.relative_to(base).as_posix(), _read(path)))
        return self.index(chunks)

    def index(self, chunks: list[Chunk]) -> "KnowledgeBase":
        self.chunks = chunks
        self._tf = [Counter(tokenize(f"{c.heading} {c.heading} {c.text}")) for c in chunks]
        self._df = Counter(term for tf in self._tf for term in tf)
        lengths = [sum(tf.values()) for tf in self._tf]
        self._avg_len = (sum(lengths) / len(lengths)) if lengths else 0.0
        return self

    def search(self, query: str, k: int = 5) -> list[tuple[Chunk, float]]:
        terms = tokenize(query)
        n = len(self.chunks)
        if not terms or not n:
            return []
        scored = []
        for chunk, tf in zip(self.chunks, self._tf):
            length = sum(tf.values()) or 1
            score = 0.0
            for term in terms:
                freq = tf.get(term)
                if not freq:
                    continue
                idf = math.log(1 + (n - self._df[term] + 0.5) / (self._df[term] + 0.5))
                score += idf * freq * (self.k1 + 1) / (
                    freq + self.k1 * (1 - self.b + self.b * length / (self._avg_len or 1))
                )
            if score > 0:
                scored.append((chunk, score))
        scored.sort(key=lambda pair: pair[1], reverse=True)
        return scored[:k]
