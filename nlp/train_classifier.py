"""Fine-tune DistilBERT pour prédire le genre d'un livre à partir de son texte."""

import json
import random
from collections import Counter
from pathlib import Path

import numpy as np
from datasets import Dataset
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
    Trainer,
    TrainingArguments,
)

from nlp.enrich import text_of
from nlp.labels import EXCLUDED_BOOK_CATEGORIES, MIN_BOOKS_PER_CLASS

DATA_PATH = Path("data/clean.json")
MODEL_NAME = "distilbert-base-uncased"
OUTPUT_DIR = Path("models/book-classifier")
SEED = 42


def charger_livres(chemin=DATA_PATH):
    """Charge les livres décrits dont le genre est assez fréquent et autorisé."""
    records = json.loads(Path(chemin).read_text(encoding="utf-8"))
    livres = [
        record
        for record in records
        if record.get("type") == "book" and record.get("description")
    ]
    comptes = Counter(record.get("site_category") for record in livres)
    genres = sorted(
        genre
        for genre, n in comptes.items()
        if genre not in EXCLUDED_BOOK_CATEGORIES and n >= MIN_BOOKS_PER_CLASS
    )
    livres = [record for record in livres if record.get("site_category") in genres]
    return livres, genres


def split_stratifie(textes, labels, test_size=0.2, random_state=SEED):
    """Sépare 80/20 en conservant la proportion de chaque genre."""
    rng = random.Random(random_state)
    indices_par_label = {}
    for i, label in enumerate(labels):
        indices_par_label.setdefault(label, []).append(i)

    train_idx = []
    test_idx = []
    for label in sorted(indices_par_label, key=str):
        indices = indices_par_label[label][:]
        rng.shuffle(indices)
        n_test = max(1, int(round(len(indices) * test_size)))
        if n_test >= len(indices):
            n_test = len(indices) - 1
        test_idx.extend(indices[:n_test])
        train_idx.extend(indices[n_test:])

    rng.shuffle(train_idx)
    rng.shuffle(test_idx)
    train_texts = [textes[i] for i in train_idx]
    test_texts = [textes[i] for i in test_idx]
    train_labels = [labels[i] for i in train_idx]
    test_labels = [labels[i] for i in test_idx]
    return train_texts, test_texts, train_labels, test_labels


def _f1_macro(y_true, y_pred):
    """Calcule le F1 macro sans scikit-learn."""
    classes = sorted(set(y_true) | set(y_pred))
    scores = []
    for classe in classes:
        tp = sum(t == classe and p == classe for t, p in zip(y_true, y_pred))
        fp = sum(t != classe and p == classe for t, p in zip(y_true, y_pred))
        fn = sum(t == classe and p != classe for t, p in zip(y_true, y_pred))
        precision = tp / (tp + fp) if (tp + fp) else 0.0
        rappel = tp / (tp + fn) if (tp + fn) else 0.0
        if precision + rappel == 0:
            scores.append(0.0)
        else:
            scores.append(2 * precision * rappel / (precision + rappel))
    return sum(scores) / len(scores) if scores else 0.0


def compute_metrics(eval_pred):
    """Calcule l'accuracy et le F1 macro pour le Trainer."""
    logits, labels = eval_pred
    predictions = np.argmax(logits, axis=-1)
    y_true = [int(x) for x in labels]
    y_pred = [int(x) for x in predictions]
    accuracy = sum(t == p for t, p in zip(y_true, y_pred)) / len(y_true)
    return {
        "accuracy": float(accuracy),
        "f1_macro": float(_f1_macro(y_true, y_pred)),
    }


def tokeniser_jeu(textes, labels, tokenizer):
    """Construit un Dataset Hugging Face tokenisé, tronqué à 256 tokens."""
    jeu = Dataset.from_dict({"text": textes, "label": labels})

    def tokenize(batch):
        return tokenizer(batch["text"], truncation=True, max_length=256)

    return jeu.map(tokenize, batched=True)


def main():
    """Entraîne le classifieur et sauvegarde le modèle dans models/book-classifier."""
    livres, genres = charger_livres()
    print(f"{len(livres)} livres")
    print("Genres :", ", ".join(genres))

    textes = [text_of(record) for record in livres]
    label2id = {genre: i for i, genre in enumerate(genres)}
    id2label = {i: genre for genre, i in label2id.items()}
    labels = [label2id[record["site_category"]] for record in livres]

    train_texts, test_texts, train_ids, test_ids = split_stratifie(textes, labels)

    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
    train_ds = tokeniser_jeu(train_texts, train_ids, tokenizer)
    test_ds = tokeniser_jeu(test_texts, test_ids, tokenizer)

    modele = AutoModelForSequenceClassification.from_pretrained(
        MODEL_NAME,
        num_labels=len(genres),
        id2label=id2label,
        label2id=label2id,
    )

    # transformers 5.27.1 : eval_strategy (et non evaluation_strategy).
    args = TrainingArguments(
        output_dir=str(OUTPUT_DIR),
        num_train_epochs=4,
        learning_rate=5e-5,
        per_device_train_batch_size=16,
        per_device_eval_batch_size=16,
        eval_strategy="epoch",
        save_strategy="epoch",
        load_best_model_at_end=True,
        metric_for_best_model="f1_macro",
        save_total_limit=1,
        report_to="none",
        seed=SEED,
    )

    # transformers 5.27.1 : processing_class (et non tokenizer).
    trainer = Trainer(
        model=modele,
        args=args,
        train_dataset=train_ds,
        eval_dataset=test_ds,
        processing_class=tokenizer,
        compute_metrics=compute_metrics,
    )

    trainer.train()
    print(trainer.evaluate())

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    trainer.save_model(str(OUTPUT_DIR))
    tokenizer.save_pretrained(str(OUTPUT_DIR))

    # Jeux conservés pour le notebook d'évaluation, avec les noms de genres.
    split = {
        "train_texts": train_texts,
        "train_labels": [id2label[i] for i in train_ids],
        "texts": test_texts,
        "labels": [id2label[i] for i in test_ids],
    }
    (OUTPUT_DIR / "test_split.json").write_text(
        json.dumps(split, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Modèle sauvegardé dans {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
