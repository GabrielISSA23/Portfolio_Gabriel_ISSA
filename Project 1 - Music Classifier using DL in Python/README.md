# Music Genre Classifier with Deep Learning

A neural network built with **TensorFlow/Keras** that predicts the genre of a track
from its Spotify audio features (danceability, energy, tempo, ...).

## Dataset

`data/genre_v2.csv`: ~42,000 tracks described by Spotify audio features and
labelled with one of **15 genres** (Underground Rap, Dark Trap, Hiphop, trance,
techno, dnb, Pop, ...).

The model uses 12 numerical features:
`danceability`, `energy`, `key`, `loudness`, `mode`, `speechiness`, `acousticness`,
`instrumentalness`, `liveness`, `valence`, `tempo`, `duration_ms`.

The classes are imbalanced (5,875 Underground Rap tracks vs 461 Pop tracks), so
training uses **balanced class weights**.

## Approach

1. **Preprocessing**: label encoding of genres, stratified 80/20 train/test split,
   feature standardization (`StandardScaler` fitted on the training set only).
2. **Model**: a fully connected network with three blocks
   `Dense (512 → 256 → 128, ReLU) → BatchNormalization → Dropout(0.3)`
   and a 15-unit softmax output.
3. **Training**: Adam optimizer, sparse categorical cross-entropy,
   20% of the training set held out for validation, early stopping and
   learning-rate reduction on plateau.
4. **Evaluation**: accuracy, per-genre classification report and a normalized
   confusion matrix on the test set.

## Results

**Test accuracy: 65.7%** on 8,461 unseen tracks across 15 genres
(a random guess would score ~7%). Training stopped after 72 epochs.

![Normalized confusion matrix](train_results/confusion_matrix.png)

The results show two very different groups of genres:

- **Electronic genres are well separated** (F1-score 0.81 to 0.96): dnb, psytrance,
  hardstyle, techhouse, techno, trance and trap have distinctive tempo, energy and
  instrumentalness profiles.
- **Hip-hop subgenres overlap a lot** (F1-score 0.23 to 0.68): Underground Rap, Rap,
  Hiphop, Dark Trap and Trap Metal are often confused with each other. Their
  audio features are very close, and the boundaries between these labels are
  subjective even for a human listener.

![Training curves](train_results/training_history.png)

Validation loss plateaus after ~30 epochs while training loss keeps decreasing:
early stopping restores the best weights before the model overfits.

Possible improvements: merge the overlapping hip-hop subgenres, or add features
that carry more information than global audio descriptors (lyrics, artist,
spectrograms).

## Usage

```bash
pip install -r requirements.txt

# Train the model: saves the model, plots and preprocessing objects in train_results/
python main.py train

# Predict genres of new tracks (CSV with the 12 feature columns)
python main.py predict data/sample_tracks.csv -o predictions.csv
```

`data/sample_tracks.csv` contains one track per genre taken from the test set,
so these tracks were never seen during training.

## Project structure

```
├── main.py               # command-line entry point (train / predict) and logging setup
├── training_model.py     # data loading, preprocessing, model, training, evaluation
├── predict.py            # loads the saved model and predicts new tracks
├── data/
│   ├── genre_v2.csv      # training dataset
│   └── sample_tracks.csv # example input for predictions
├── train_results/        # plots and saved model (generated)
└── logs/                 # application logs (generated)
```
