class Embedder:
    """Thin wrapper over sentence-transformers. Handles the e5 'query:'/'passage:' prefixes."""

    def __init__(self, model_name: str):
        from sentence_transformers import SentenceTransformer

        self.model = SentenceTransformer(model_name)
        self.use_prefix = "e5" in model_name.lower()
        dim = getattr(self.model, "get_embedding_dimension", None) or self.model.get_sentence_embedding_dimension
        self.dim = dim()  # renamed in newer sentence-transformers
        # Below this best-match similarity the retrieval is treated as weak (pipeline: rephrase once, then
        # "not in my records"). E5 scores everything fairly high: on the earlier 263-record dataset, 20 BIS
        # questions scored 0.83-0.91 and 9 unrelated ones (IPL, recipes, weather...) 0.73-0.81.
        # Recalibrate when changing the model.
        self.min_relevance = 0.82 if self.use_prefix else 0.0

    def _encode(self, texts: list[str]) -> list[list[float]]:
        return self.model.encode(texts, normalize_embeddings=True, show_progress_bar=False).tolist()

    def embed_passages(self, texts: list[str]) -> list[list[float]]:
        return self._encode([f"passage: {t}" for t in texts] if self.use_prefix else texts)

    def embed_query(self, text: str) -> list[float]:
        return self._encode([f"query: {text}" if self.use_prefix else text])[0]
