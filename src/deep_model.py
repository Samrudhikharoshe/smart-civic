"""Optional PyTorch (LSTM) text classifier.

The deep model complements the scikit-learn classifier.  It is entirely
optional: if PyTorch is not installed or the model has not been trained yet,
:func:`predict_deep` simply returns ``None`` and the caller falls back.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from . import config
from .nlp import clean_text

try:  # pragma: no cover - import guard
    import torch
    import torch.nn as nn
    from torch.utils.data import DataLoader, TensorDataset

    _TORCH_AVAILABLE = True
except Exception:  # pragma: no cover
    torch = None
    nn = None
    DataLoader = None
    TensorDataset = None
    _TORCH_AVAILABLE = False

PAD_TOKEN = "<pad>"
UNK_TOKEN = "<unk>"
MAX_LEN = 32
EMBED_DIM = 64
HIDDEN_DIM = 64
BATCH_SIZE = 64


def torch_available() -> bool:
    return _TORCH_AVAILABLE


def model_exists(model_path: Path | None = None) -> bool:
    return (model_path or config.DEEP_MODEL_PATH).exists()


# --------------------------------------------------------------------------- #
# Model definition (only meaningful when torch is importable)
# --------------------------------------------------------------------------- #
if _TORCH_AVAILABLE:  # pragma: no cover - exercised only with torch installed

    class LSTMClassifier(nn.Module):
        def __init__(self, vocab_size: int, n_classes: int) -> None:
            super().__init__()
            self.embedding = nn.Embedding(vocab_size, EMBED_DIM, padding_idx=0)
            self.lstm = nn.LSTM(
                EMBED_DIM, HIDDEN_DIM, batch_first=True, bidirectional=True
            )
            self.dropout = nn.Dropout(0.3)
            self.fc = nn.Linear(HIDDEN_DIM * 2, n_classes)

        def forward(self, x):  # noqa: D102 - nn.Module
            embedded = self.embedding(x)
            output, _ = self.lstm(embedded)
            pooled = output.mean(dim=1)
            return self.fc(self.dropout(pooled))

else:  # pragma: no cover

    class LSTMClassifier:  # type: ignore
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            raise RuntimeError("PyTorch is not installed")


# --------------------------------------------------------------------------- #
# Encoding helpers
# --------------------------------------------------------------------------- #
def build_vocab(texts: list[str], min_freq: int = 1) -> dict[str, int]:
    from collections import Counter

    counter: Counter[str] = Counter()
    for text in texts:
        counter.update(clean_text(text).split())
    vocab = {PAD_TOKEN: 0, UNK_TOKEN: 1}
    for token, freq in counter.most_common():
        if freq >= min_freq:
            vocab[token] = len(vocab)
    return vocab


def encode(text: str, vocab: dict[str, int], max_len: int = MAX_LEN) -> list[int]:
    tokens = clean_text(text).split()[:max_len]
    ids = [vocab.get(token, vocab[UNK_TOKEN]) for token in tokens]
    ids += [vocab[PAD_TOKEN]] * (max_len - len(ids))
    return ids


# --------------------------------------------------------------------------- #
# Training / inference
# --------------------------------------------------------------------------- #
def train_deep(
    dataset_path: Path | None = None,
    model_path: Path | None = None,
    *,
    epochs: int = 8,
    max_len: int = MAX_LEN,
    seed: int = 42,
    verbose: bool = True,
) -> dict[str, Any]:
    """Train the LSTM classifier and persist it. Returns metrics."""
    if not _TORCH_AVAILABLE:  # pragma: no cover
        raise RuntimeError("PyTorch is not installed")

    import pandas as pd

    dataset_path = dataset_path or config.DATASET_PATH
    model_path = model_path or config.DEEP_MODEL_PATH

    torch.manual_seed(seed)
    frame = pd.read_csv(dataset_path).fillna("")
    texts = (frame["title"] + ". " + frame["description"]).tolist()
    labels = sorted(frame["category"].unique().tolist())
    label_index = {label: index for index, label in enumerate(labels)}
    targets = [label_index[label] for label in frame["category"].tolist()]

    vocab = build_vocab(texts)
    features = [encode(text, vocab, max_len) for text in texts]

    x = torch.tensor(features, dtype=torch.long)
    y = torch.tensor(targets, dtype=torch.long)
    dataset = TensorDataset(x, y)
    loader = DataLoader(dataset, batch_size=BATCH_SIZE, shuffle=True)

    model = LSTMClassifier(len(vocab), len(labels))
    optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)
    criterion = nn.CrossEntropyLoss()

    model.train()
    final_loss = 0.0
    for epoch in range(epochs):
        total_loss = 0.0
        correct = 0
        seen = 0
        for batch_x, batch_y in loader:
            optimizer.zero_grad()
            logits = model(batch_x)
            loss = criterion(logits, batch_y)
            loss.backward()
            optimizer.step()
            total_loss += float(loss.item()) * len(batch_y)
            correct += int((logits.argmax(dim=1) == batch_y).sum().item())
            seen += len(batch_y)
        final_loss = total_loss / max(1, seen)
        if verbose:
            print(f"epoch {epoch + 1}/{epochs} - loss {final_loss:.4f} - acc {correct / max(1, seen):.3f}")

    model_path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(
        {
            "state_dict": model.state_dict(),
            "vocab": vocab,
            "labels": labels,
            "max_len": max_len,
            "dim": EMBED_DIM,
            "hidden": HIDDEN_DIM,
            "final_loss": final_loss,
            "n_samples": len(texts),
        },
        model_path,
    )
    return {
        "epochs": epochs,
        "final_loss": round(final_loss, 4),
        "n_samples": len(texts),
        "vocab_size": len(vocab),
        "classes": len(labels),
    }


_deep_cache: dict[str, Any] | None = None


def _load(model_path: Path | None = None) -> dict[str, Any] | None:
    global _deep_cache
    if _deep_cache is not None:
        return _deep_cache
    if not (_TORCH_AVAILABLE and model_exists(model_path)):
        return None
    _deep_cache = torch.load(model_path or config.DEEP_MODEL_PATH, weights_only=False)
    return _deep_cache


def predict_deep(text: str) -> tuple[str, float] | None:
    """Return ``(category, confidence)`` or ``None`` when unavailable."""
    artifact = _load()
    if artifact is None:
        return None
    vocab = artifact["vocab"]
    labels = artifact["labels"]
    model = LSTMClassifier(len(vocab), len(labels))
    model.load_state_dict(artifact["state_dict"])
    model.eval()
    tensor = torch.tensor([encode(text, vocab, artifact.get("max_len", MAX_LEN))])
    with torch.no_grad():
        probabilities = torch.softmax(model(tensor), dim=1)[0]
    index = int(probabilities.argmax())
    return labels[index], round(float(probabilities[index]), 3)
