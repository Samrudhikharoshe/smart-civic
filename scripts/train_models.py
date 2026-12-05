"""Train the AI models used by Smart Civic.

Usage::

    python -m scripts.train_models            # train sklearn + deep (if torch)
    python -m scripts.train_models --no-deep  # train only the sklearn model
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import classifier, config, deep_model  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Train Smart Civic models")
    parser.add_argument("--dataset", type=Path, default=config.DATASET_PATH)
    parser.add_argument("--no-deep", action="store_true", help="skip the PyTorch model")
    parser.add_argument("--epochs", type=int, default=8)
    args = parser.parse_args()

    if not args.dataset.exists():
        print(f"Dataset not found at {args.dataset}. Generating it first...")
        from scripts.generate_dataset import write_dataset

        write_dataset(args.dataset)

    print("=" * 64)
    print("Training scikit-learn category / priority classifier")
    print("=" * 64)
    metrics = classifier.train(dataset_path=args.dataset)
    for key, value in metrics.items():
        print(f"  {key:>20}: {value}")

    if not args.no_deep and deep_model.torch_available():
        print("=" * 64)
        print("Training PyTorch LSTM classifier")
        print("=" * 64)
        deep_metrics = deep_model.train_deep(dataset_path=args.dataset, epochs=args.epochs)
        for key, value in deep_metrics.items():
            print(f"  {key:>20}: {value}")
    else:
        reason = "disabled" if args.no_deep else "PyTorch not installed"
        print(f"Skipping deep model ({reason}).")

    print("\nDone. Model artifacts written to", config.MODELS_DIR)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
