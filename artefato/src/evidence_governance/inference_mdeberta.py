"""The real NLI classifier of D-139: mDeBERTa-v3 multilingual, trained on XNLI.

Kept apart from `inference.py` so that only the manual selection, approval and
L2+I commands import transformers and torch (optional group `selection`).
Tests inject `pipeline_factory` and never download the model.
"""

from collections.abc import Callable

from evidence_governance.inference import InferenceScores

MODEL_ID = "MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7"
# Commit do modelo no Hub. Fica vazio até o download autorizado pelo autor;
# o valor real é gravado aqui a partir do que o Hub devolver, nunca escrito à mão.
REVISION = "b5113eb38ab63efdd7f280f8c144ea8b13f978ce"
MAX_TOKENS = 512

Pipeline = Callable[[str, str], tuple[dict[str, float], bool]]


def _hugging_face_pipeline(model_id: str, revision: str) -> Pipeline:
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(model_id, revision=revision)
    model = AutoModelForSequenceClassification.from_pretrained(model_id, revision=revision)
    model.eval()
    labels = {index: name.lower() for index, name in model.config.id2label.items()}

    def run(premise: str, hypothesis: str) -> tuple[dict[str, float], bool]:
        full = tokenizer(premise, hypothesis)["input_ids"]
        encoded = tokenizer(
            premise,
            hypothesis,
            truncation="only_first",
            max_length=MAX_TOKENS,
            return_tensors="pt",
        )
        with torch.no_grad():
            probabilities = torch.softmax(model(**encoded).logits[0], dim=-1).tolist()
        return (
            {labels[index]: value for index, value in enumerate(probabilities)},
            len(full) > MAX_TOKENS,
        )

    return run


class MdebertaClassifier:
    def __init__(
        self,
        model_id: str = MODEL_ID,
        revision: str = REVISION,
        pipeline_factory: Callable[[str, str], Pipeline] | None = None,
    ) -> None:
        if not revision:
            raise ValueError("revisão do modelo não fixada: grave o commit do Hub em REVISION")
        self.model_id = model_id
        self.revision = revision
        self._run = (pipeline_factory or _hugging_face_pipeline)(model_id, revision)

    def classify(self, premise: str, hypothesis: str) -> InferenceScores:
        probabilities, truncated = self._run(premise, hypothesis)
        return InferenceScores(
            entailment=probabilities["entailment"],
            neutral=probabilities["neutral"],
            contradiction=probabilities["contradiction"],
            truncated=truncated,
        )
