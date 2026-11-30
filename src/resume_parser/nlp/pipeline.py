from functools import lru_cache

import spacy
from spacy.language import Language


@lru_cache(maxsize=2)
def load_resume_nlp(model_name: str = "blank-en") -> Language:
    nlp = spacy.blank("en") if model_name == "blank-en" else spacy.load(model_name)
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
