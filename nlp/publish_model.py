"""Publie le classifieur de livres local vers un dépôt Hugging Face."""

import sys
from pathlib import Path

from huggingface_hub import HfApi

MODEL_DIR = Path("models/book-classifier")


def publier(repo_id, dossier=MODEL_DIR):
    """Crée le dépôt s'il n'existe pas, puis envoie le dossier du modèle."""
    dossier = Path(dossier)
    if not dossier.exists():
        raise FileNotFoundError(
            f"Le dossier {dossier} est introuvable. Lance d'abord python -m nlp.train_classifier."
        )

    api = HfApi()
    # exist_ok=True : on réutilise le dépôt s'il a déjà été créé.
    api.create_repo(repo_id, exist_ok=True)
    api.upload_folder(repo_id=repo_id, folder_path=dossier)
    print(f"Modèle envoyé vers https://huggingface.co/{repo_id}")


def main():
    """Lit l'identifiant du dépôt et publie models/book-classifier."""
    if len(sys.argv) < 2:
        print("Usage : python -m nlp.publish_model utilisateur/nom-du-modele")
        sys.exit(1)
    publier(sys.argv[1])


if __name__ == "__main__":
    main()
