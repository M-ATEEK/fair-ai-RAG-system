class NLIChecker:
    def __init__(self, model_name: str):
        self.model_name = model_name
        self._pipe = None

    def pipe(self):
        if self._pipe is None:
            from transformers import pipeline

            self._pipe = pipeline("text-classification", model=self.model_name, truncation=True)
        return self._pipe

    def entailed(self, passage: str, sentences: list[str]) -> bool:
        if not sentences:
            return False
        inputs = [{"text": passage[:2000], "text_pair": s} for s in sentences]
        for result in self.pipe()(inputs, top_k=None):
            for label in result:
                if "entail" in label["label"].lower() and label["score"] >= 0.5:
                    return True
        return False


def get_checker():
    from app.settings import settings

    if not settings.nli_enabled:
        return None
    return NLIChecker(settings.nli_model)
