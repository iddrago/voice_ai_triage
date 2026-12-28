from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

FAQ_PATH = Path(__file__).resolve().parent.parent / "data" / "faq_pricing.md"


class FAQRag:
    def __init__(self, threshold: float = 0.22):
        self.threshold = threshold
        raw = FAQ_PATH.read_text(encoding="utf-8")
        # Split into bullet/sentence chunks
        self.chunks = [
            line.strip().lstrip("- ").strip()
            for line in raw.splitlines()
            if line.strip() and not line.strip().startswith("#")
        ]
        self.vectorizer = TfidfVectorizer(stop_words="english")
        self.matrix = self.vectorizer.fit_transform(self.chunks)

    def query(self, question: str) -> tuple[bool, str | None, float]:
        q_lower = question.lower()
        # Explicit guardrail: we do not know exact total repair costs
        if "repair cost" in q_lower or "how much will the repair" in q_lower or "total cost" in q_lower:
            return (
                False,
                "I do not have the exact repair cost in our FAQ—our technician quotes it after inspection. Passing you to a human agent.",
                0.0,
            )

        q_vec = self.vectorizer.transform([question])
        sims = cosine_similarity(q_vec, self.matrix)[0]
        best_idx = int(sims.argmax())
        best_score = float(sims[best_idx])
        if best_score >= self.threshold:
            return True, self.chunks[best_idx], best_score
        return (
            False,
            "I could not find that answer in our FAQ/price list. Passing your query to a human agent.",
            best_score,
        )


faq_rag = FAQRag()