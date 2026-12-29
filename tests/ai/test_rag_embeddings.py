
from unittest.mock import MagicMock

import pytest

from ai.rag import embeddings


def test_generate_embedding_returns_list(monkeypatch):
    model = MagicMock()
    model.encode.return_value.tolist.return_value = [0.1, 0.2, 0.3]

    monkeypatch.setattr(embeddings, "model", model)

    result = embeddings.generate_embedding("Travel reimbursement policy")

    assert result == [0.1, 0.2, 0.3]
    model.encode.assert_called_once_with(
        "Travel reimbursement policy",
        normalize_embeddings=True,
    )


@pytest.mark.parametrize("text", ["", " ", "\n", None])
def test_generate_embedding_rejects_empty_text(text):
    with pytest.raises(ValueError, match="Text cannot be empty"):
        embeddings.generate_embedding(text)


def test_generate_embeddings_returns_empty_list_for_empty_input():
    assert embeddings.generate_embeddings([]) == []


def test_generate_embeddings_returns_vectors(monkeypatch):
    model = MagicMock()
    model.encode.return_value.tolist.return_value = [
        [0.1, 0.2],
        [0.3, 0.4],
    ]

    monkeypatch.setattr(embeddings, "model", model)

    texts = ["Travel policy", "Meal allowance policy"]
    result = embeddings.generate_embeddings(texts)

    assert result == [[0.1, 0.2], [0.3, 0.4]]
    model.encode.assert_called_once_with(
        texts,
        normalize_embeddings=True,
        batch_size=32,
        show_progress_bar=True,
    )


@pytest.mark.parametrize(
    "texts",
    [
        [""],
        ["Travel policy", ""],
        [" ", "Meal policy"],
    ],
)
def test_generate_embeddings_rejects_empty_values(texts):
    with pytest.raises(ValueError, match="Texts cannot contain empty values"):
        embeddings.generate_embeddings(texts)
