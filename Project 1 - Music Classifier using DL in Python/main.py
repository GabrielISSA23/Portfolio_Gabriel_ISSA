"""Entry point.

    python main.py train                          # train and evaluate the model
    python main.py predict data/sample_tracks.csv # predict genres of new tracks
"""

import argparse
import logging
import logging.handlers
import os
from pathlib import Path

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")  # hide TensorFlow info messages

BASE_DIR = Path(__file__).resolve().parent
LOG_DIR = BASE_DIR / "logs"
LOG_FILE = LOG_DIR / "application.log"


def setup_logging() -> None:
    """Log to the console and to a rotating file in logs/."""
    LOG_DIR.mkdir(exist_ok=True)
    file_handler = logging.handlers.RotatingFileHandler(
        LOG_FILE, maxBytes=1_000_000, backupCount=5, encoding="utf-8"
    )
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        handlers=[file_handler, logging.StreamHandler()],
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Music genre classifier")
    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("train", help="train the model and save results in train_results/")

    predict_parser = commands.add_parser("predict", help="predict genres from a CSV file")
    predict_parser.add_argument("input", type=Path, help="CSV file with the audio features")
    predict_parser.add_argument("-o", "--output", type=Path, help="where to save predictions")

    args = parser.parse_args()
    setup_logging()

    # Imported here so that `python main.py --help` stays fast (TensorFlow is slow to load)
    if args.command == "train":
        from training_model import run_training
        run_training()
    else:
        from predict import predict_file
        predict_file(args.input, args.output)


if __name__ == "__main__":
    main()
