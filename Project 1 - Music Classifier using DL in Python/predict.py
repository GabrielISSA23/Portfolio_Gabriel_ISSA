"""Predict the genre of new tracks with the model trained by training_model.py."""

import logging
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import tensorflow as tf

from training_model import ENCODER_FILE, FEATURES, MODEL_FILE, SCALER_FILE

logger = logging.getLogger(__name__)


def load_artifacts():
    """Load the trained model with the scaler and label encoder fitted during training."""
    missing = [p.name for p in (MODEL_FILE, SCALER_FILE, ENCODER_FILE) if not p.exists()]
    if missing:
        raise FileNotFoundError(
            f"Missing {', '.join(missing)}: run `python main.py train` first."
        )
    model = tf.keras.models.load_model(MODEL_FILE)
    return model, joblib.load(SCALER_FILE), joblib.load(ENCODER_FILE)


def predict(tracks: pd.DataFrame) -> pd.DataFrame:
    """Return the input tracks with a predicted genre and its confidence."""
    missing = [col for col in FEATURES if col not in tracks.columns]
    if missing:
        raise ValueError(f"Input is missing feature columns: {missing}")

    model, scaler, encoder = load_artifacts()
    probabilities = model.predict(scaler.transform(tracks[FEATURES]), verbose=0)

    result = tracks.copy()
    result["predicted_genre"] = encoder.inverse_transform(np.argmax(probabilities, axis=1))
    result["confidence"] = probabilities.max(axis=1).round(3)
    return result


def predict_file(input_path: Path, output_path: Path | None = None) -> pd.DataFrame:
    """Predict genres for every track of a CSV file and optionally save the result."""
    result = predict(pd.read_csv(input_path))

    shown = [c for c in ("song_name", "genre", "predicted_genre", "confidence") if c in result]
    logger.info("Predictions for %s:\n%s", input_path.name, result[shown].to_string(index=False))

    if "genre" in result:  # true labels available: report accuracy on this file
        accuracy = (result["genre"] == result["predicted_genre"]).mean()
        logger.info("Accuracy on this file: %.1f%%", accuracy * 100)

    if output_path:
        result.to_csv(output_path, index=False)
        logger.info("Predictions saved to %s", output_path)
    return result
