"""Train a dense neural network that predicts a track's music genre
from its Spotify audio features."""

import logging
import sys
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")  # render plots to files, no display needed
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import tensorflow as tf
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.utils.class_weight import compute_class_weight

logger = logging.getLogger(__name__)

# --- Paths ---------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "data" / "genre_v2.csv"
RESULTS_DIR = BASE_DIR / "train_results"
MODEL_FILE = RESULTS_DIR / "music_genre_classifier.keras"
SCALER_FILE = RESULTS_DIR / "scaler.joblib"
ENCODER_FILE = RESULTS_DIR / "label_encoder.joblib"

# --- Hyperparameters -----------------------------------------------------
FEATURES = [
    "danceability", "energy", "key", "loudness", "mode", "speechiness",
    "acousticness", "instrumentalness", "liveness", "valence", "tempo",
    "duration_ms",
]
TARGET = "genre"
TEST_SIZE = 0.2
VALIDATION_SPLIT = 0.2
EPOCHS = 100  # upper bound, early stopping decides when to stop
BATCH_SIZE = 32
LEARNING_RATE = 1e-3
DROPOUT = 0.3
RANDOM_SEED = 42


def load_data(path: Path = DATA_FILE) -> pd.DataFrame:
    """Load the dataset and keep only the columns used by the model."""
    data = pd.read_csv(path, low_memory=False)
    data = data[FEATURES + [TARGET]].dropna()
    logger.info("Loaded %d tracks, %d genres", len(data), data[TARGET].nunique())
    return data


def preprocess(data: pd.DataFrame):
    """Encode labels, split train/test and standardize the features."""
    encoder = LabelEncoder()
    y = encoder.fit_transform(data[TARGET])

    x_train, x_test, y_train, y_test = train_test_split(
        data[FEATURES], y, test_size=TEST_SIZE, random_state=RANDOM_SEED, stratify=y
    )

    # Fit the scaler on the training set only to avoid data leakage
    scaler = StandardScaler()
    x_train = scaler.fit_transform(x_train)
    x_test = scaler.transform(x_test)

    return x_train, x_test, y_train, y_test, scaler, encoder


def build_model(n_features: int, n_classes: int) -> tf.keras.Model:
    """Three dense blocks (Dense -> BatchNorm -> Dropout) and a softmax output."""
    model = tf.keras.Sequential([tf.keras.Input(shape=(n_features,))])
    for units in (512, 256, 128):
        model.add(tf.keras.layers.Dense(units, activation="relu"))
        model.add(tf.keras.layers.BatchNormalization())
        model.add(tf.keras.layers.Dropout(DROPOUT))
    model.add(tf.keras.layers.Dense(n_classes, activation="softmax"))

    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=LEARNING_RATE),
        loss="sparse_categorical_crossentropy",  # labels are integers
        metrics=["accuracy"],
    )
    return model


def train(model: tf.keras.Model, x_train, y_train) -> tf.keras.callbacks.History:
    """Fit the model with early stopping and class weights (genres are imbalanced)."""
    classes = np.unique(y_train)
    weights = compute_class_weight("balanced", classes=classes, y=y_train)
    class_weight = dict(zip(classes, weights))

    callbacks = [
        tf.keras.callbacks.EarlyStopping(
            monitor="val_loss", patience=8, restore_best_weights=True
        ),
        tf.keras.callbacks.ReduceLROnPlateau(
            monitor="val_loss", factor=0.5, patience=3, min_lr=1e-6
        ),
    ]

    history = model.fit(
        x_train,
        y_train,
        validation_split=VALIDATION_SPLIT,
        epochs=EPOCHS,
        batch_size=BATCH_SIZE,
        class_weight=class_weight,
        callbacks=callbacks,
        verbose=2,
    )
    logger.info("Training stopped after %d epochs", len(history.history["loss"]))
    return history


def plot_history(history: tf.keras.callbacks.History, path: Path) -> None:
    """Save the loss and accuracy curves (train vs validation)."""
    fig, axes = plt.subplots(1, 2, figsize=(12, 4))
    for ax, metric in zip(axes, ("loss", "accuracy")):
        ax.plot(history.history[metric], label="train")
        ax.plot(history.history[f"val_{metric}"], label="validation")
        ax.set_title(metric.capitalize())
        ax.set_xlabel("Epoch")
        ax.legend()
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)


def evaluate(model: tf.keras.Model, x_test, y_test, encoder: LabelEncoder) -> float:
    """Log test accuracy and per-genre report, save a normalized confusion matrix."""
    _, accuracy = model.evaluate(x_test, y_test, verbose=0)
    logger.info("Test accuracy: %.3f", accuracy)

    predicted = np.argmax(model.predict(x_test, verbose=0), axis=1)
    logger.info(
        "Classification report:\n%s",
        classification_report(y_test, predicted, target_names=encoder.classes_),
    )

    # Normalized per true genre: each row reads as "% of this genre predicted as..."
    matrix = confusion_matrix(y_test, predicted, normalize="true")
    fig, ax = plt.subplots(figsize=(12, 10))
    sns.heatmap(
        matrix, cmap="Blues", vmin=0, vmax=1, ax=ax,
        xticklabels=encoder.classes_, yticklabels=encoder.classes_,
    )
    # Annotate cells by hand (seaborn's annot only fills the first row with matplotlib >= 3.8)
    for (i, j), value in np.ndenumerate(matrix):
        if value >= 0.01:
            ax.text(j + 0.5, i + 0.5, f"{value:.2f}", ha="center", va="center",
                    fontsize=8, color="white" if value > 0.5 else "black")
    ax.set_xlabel("Predicted genre")
    ax.set_ylabel("True genre")
    ax.set_title(f"Normalized confusion matrix (test accuracy: {accuracy:.1%})")
    fig.tight_layout()
    fig.savefig(RESULTS_DIR / "confusion_matrix.png", dpi=120)
    plt.close(fig)
    return accuracy


def save_artifacts(model, scaler, encoder) -> None:
    """Save everything predict.py needs to classify new tracks."""
    model.save(MODEL_FILE)
    joblib.dump(scaler, SCALER_FILE)
    joblib.dump(encoder, ENCODER_FILE)
    logger.info("Model, scaler and label encoder saved to %s", RESULTS_DIR)


def run_training() -> None:
    RESULTS_DIR.mkdir(exist_ok=True)
    tf.keras.utils.set_random_seed(RANDOM_SEED)

    try:
        data = load_data()
    except (FileNotFoundError, KeyError):
        logger.critical("Could not load training data from %s", DATA_FILE, exc_info=True)
        sys.exit(1)

    x_train, x_test, y_train, y_test, scaler, encoder = preprocess(data)
    model = build_model(n_features=x_train.shape[1], n_classes=len(encoder.classes_))
    model.summary(print_fn=lambda line, *args, **kwargs: logger.info(line))

    history = train(model, x_train, y_train)
    plot_history(history, RESULTS_DIR / "training_history.png")
    evaluate(model, x_test, y_test, encoder)
    save_artifacts(model, scaler, encoder)
