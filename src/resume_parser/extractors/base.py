from dataclasses import dataclass, field


@dataclass
class ExtractionResult:
    text: str
    metadata: dict = field(default_factory=dict)
