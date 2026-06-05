import os
import re
import pickle
import argparse
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer
import faiss


class FilingIndexer:
    def __init__(
        self,
        folder_path="10-k_10-q",
        model_name="intfloat/e5-base-v2",
        index_path="filings.faiss",
        chunks_path="chunks.pkl"
    ):
        self.folder_path = folder_path
        self.model_name = model_name
        self.model = SentenceTransformer(model_name)
        self.index_path = index_path
        self.chunks_path = chunks_path
        self.index = None
        self.chunks = []

    def parse_filename(self, filename):
        name = filename.replace(".pdf", "")
        parts = name.split("_")

        company = parts[0].upper()
        rest = "_".join(parts[1:]).lower()

        filing_type = "10-Q" if "q" in rest else "10-K"

        year_match = re.search(r"(20\d{2}|\d{2})", rest)
        year = None

        if year_match:
            raw = year_match.group(1)
            year = int(raw) if len(raw) == 4 else int("20" + raw)

        return company, filing_type, year

    def extract_pdf_text(self, path):
        reader = PdfReader(path)
        pages = []

        for i, page in enumerate(reader.pages):
            text = page.extract_text() or ""

            if text.strip():
                pages.append((i + 1, text))

        return pages

    def clean_text(self, text):
        text = text.replace("\x00", " ")
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    def split_into_sentences(self, text):
        text = re.sub(r"\s+", " ", text).strip()

        sentences = re.split(
            r"(?<=[.!?])\s+(?=[A-Z0-9])",
            text
        )

        return [s.strip() for s in sentences if len(s.strip()) > 20]

    def chunk_text(self, text, max_chars=1500, overlap_sentences=2):
        text = self.clean_text(text)

        raw_paragraphs = re.split(r"\n\s*\n+", text)

        paragraphs = [
            p.strip()
            for p in raw_paragraphs
            if len(p.strip()) > 50
        ]

        if len(paragraphs) <= 1:
            sentences = self.split_into_sentences(text)
        else:
            sentences = []

            for paragraph in paragraphs:
                paragraph_sentences = self.split_into_sentences(paragraph)

                if paragraph_sentences:
                    sentences.extend(paragraph_sentences)
                else:
                    sentences.append(paragraph)

        chunks = []
        current = []
        current_len = 0

        for sentence in sentences:
            sentence_len = len(sentence)

            if current and current_len + sentence_len > max_chars:
                chunk = " ".join(current).strip()

                if chunk:
                    chunks.append(chunk)

                current = current[-overlap_sentences:] if overlap_sentences > 0 else []
                current_len = sum(len(s) for s in current)

            current.append(sentence)
            current_len += sentence_len

        if current:
            chunk = " ".join(current).strip()

            if chunk:
                chunks.append(chunk)

        return chunks

    def build_embedding_text(self, chunk):
        return (
            f"passage: Company: {chunk['company']}. "
            f"Filing: {chunk['filing_type']} {chunk['year']}. "
            f"Source: {chunk['filename']}. "
            f"Page: {chunk['page']}. "
            f"Citation: {chunk['citation']}. "
            f"Text: {chunk['text']}"
        )

    def build_index(self):
        all_chunks = []

        for filename in sorted(os.listdir(self.folder_path)):
            if not filename.lower().endswith(".pdf"):
                continue

            path = os.path.join(self.folder_path, filename)
            company, filing_type, year = self.parse_filename(filename)

            print(f"Reading {filename}...")

            try:
                pages = self.extract_pdf_text(path)
            except Exception as e:
                print(f"  failed to read {filename}: {e}")
                continue

            for page_num, page_text in pages:
                page_chunks = self.chunk_text(page_text)

                for chunk_id, chunk in enumerate(page_chunks, start=1):
                    if len(chunk.strip()) < 100:
                        continue

                    citation = f"{company} {filing_type} {year}, {filename}, page {page_num}"

                    all_chunks.append({
                        "company": company,
                        "filing_type": filing_type,
                        "year": year,
                        "filename": filename,
                        "page": page_num,
                        "chunk_id": chunk_id,
                        "citation": citation,
                        "text": chunk
                    })

        self.chunks = all_chunks

        if not self.chunks:
            raise ValueError("No chunks were created. Check folder path and PDFs.")

        texts = [self.build_embedding_text(c) for c in self.chunks]

        print(f"Embedding {len(texts)} chunks...")

        embeddings = self.model.encode(
            texts,
            convert_to_numpy=True,
            show_progress_bar=True
        )

        faiss.normalize_L2(embeddings)

        self.index = faiss.IndexFlatIP(embeddings.shape[1])
        self.index.add(embeddings)

        print("Index built.")

    def search(self, query, top_k=6):
        if self.index is None:
            raise ValueError("Index is not loaded or built.")

        query_embedding = self.model.encode(
            [f"query: {query}"],
            convert_to_numpy=True
        )

        faiss.normalize_L2(query_embedding)

        scores, indices = self.index.search(query_embedding, top_k)

        results = []

        for score, idx in zip(scores[0], indices[0]):
            if idx == -1:
                continue

            item = self.chunks[idx].copy()
            item["score"] = float(score)
            results.append(item)

        return results

    def save(self):
        if self.index is None:
            raise ValueError("No FAISS index to save.")

        faiss.write_index(self.index, self.index_path)

        with open(self.chunks_path, "wb") as f:
            pickle.dump(self.chunks, f)

        print(f"Saved FAISS index to {self.index_path}")
        print(f"Saved chunks to {self.chunks_path}")

    def load(self):
        self.index = faiss.read_index(self.index_path)

        with open(self.chunks_path, "rb") as f:
            self.chunks = pickle.load(f)

        print(f"Loaded {len(self.chunks)} chunks.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Build or rebuild FAISS embeddings for SEC filing PDFs."
    )

    parser.add_argument(
        "--folder",
        default="10-k_10-q",
        help="Folder containing filing PDFs."
    )

    parser.add_argument(
        "--index",
        default="filings.faiss",
        help="Output FAISS index path."
    )

    parser.add_argument(
        "--chunks",
        default="chunks.pkl",
        help="Output chunks pickle path."
    )

    parser.add_argument(
        "--model",
        default="intfloat/e5-base-v2",
        help="SentenceTransformer embedding model."
    )

    args = parser.parse_args()

    indexer = FilingIndexer(
        folder_path=args.folder,
        model_name=args.model,
        index_path=args.index,
        chunks_path=args.chunks
    )

    indexer.build_index()
    indexer.save()