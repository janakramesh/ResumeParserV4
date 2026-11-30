from functools import lru_cache
import logging

import spacy
from spacy.language import Language


LOGGER = logging.getLogger(__name__)


@lru_cache(maxsize=2)
def load_resume_nlp(model_name: str = "blank-en") -> Language:
    if model_name == "blank-en":
        nlp = spacy.blank("en")
    else:
        try:
            nlp = spacy.load(model_name)
        except (OSError, IOError) as exc:
            LOGGER.warning(
                "spaCy model '%s' unavailable; falling back to blank English pipeline: %s",
                model_name,
                exc,
            )
            nlp = spacy.blank("en")
    if "entity_ruler" not in nlp.pipe_names:
        ruler = nlp.add_pipe("entity_ruler")
        ruler.add_patterns([
            {"label": "DEGREE", "pattern": [{"LOWER": {"IN": ["bachelor", "master", "b.sc", "b.tech", "m.tech", "mba", "phd"]}}]},
        ])
    return nlp


class ResumeNlpPipeline:
    def __init__(self, model_name: str = "blank-en") -> None:
        self.nlp = load_resume_nlp(model_name)

    def __call__(self, text: str):
        return self.nlp(text)

    def batch(self, texts: list[str], batch_size: int = 32):
        if batch_size < 1:
            raise ValueError("batch_size must be at least 1")
        return list(self.nlp.pipe(texts, batch_size=batch_size))
