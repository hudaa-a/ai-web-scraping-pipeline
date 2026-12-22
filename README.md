# TRACE · AI-Powered Web Scraping and Intelligent Data Extraction

[![Tests](https://github.com/hudaa-a/ai-web-scraping-pipeline/actions/workflows/tests.yml/badge.svg)](https://github.com/hudaa-a/ai-web-scraping-pipeline/actions/workflows/tests.yml)

TRACE collecte des livres, des citations, des produits et des articles depuis des sites d'entraînement au scraping et depuis une adresse publique, puis nettoie chaque enregistrement selon le contrat JSON du projet. Des modèles Hugging Face Transformers classent les textes et extraient des entités nommées, avant stockage dans PostgreSQL. Une API FastAPI et un dashboard Streamlit permettent de lancer le pipeline, de rechercher les items et d'explorer les résultats.

## 1. Vidéo de présentation et démo

Lien : [présentation et démo TRACE](https://drive.google.com/file/d/1ChBsR1c-cbr7BjqBOluGp15sUaW1z01c/view?usp=drive_link)

- Démonstration de l'application : collecte d'un site, analyse IA, recherche dans le dashboard, adresse libre.
- Partie de chaque membre : Sabrine, collecte et nettoyage ; Rania, intelligence artificielle ; Houda, base, API, dashboard et CI.

## 2. Technologies et frameworks utilisés

| Catégorie | Technologie | Version | Rôle dans le projet |
| --- | --- | --- | --- |
| Langage | Python | 3.11 | Langage du pipeline, de l'API, du dashboard et des tests |
| Collecte | Requests | 2.34.2 | Téléchargement HTTP des pages statiques et des adresses libres |
| Collecte | Beautiful Soup | 4.15.0 | Extraction HTML des citations, des produits et des pages génériques |
| Collecte | Scrapy | 2.20.0 | Collecte paginée du catalogue books.toscrape.com |
| Collecte | Playwright (Chromium) | 1.66.1 | Rendu JavaScript des citations et repli des pages trop courtes |
| Collecte | trafilatura | 2.4.0 | Extraction du texte, du titre, de l'auteur et de la date d'un article |
| Données | Pandas | 3.1.2 | Nettoyage, normalisation et production du contrat JSON |
| Intelligence artificielle | Transformers | 5.27.1 | Chargement des pipelines de classification, zero-shot et NER |
| Intelligence artificielle | PyTorch | 2.16.0+cpu | Moteur d'exécution des modèles Hugging Face |
| Intelligence artificielle | Datasets | 5.2.0 | Jeux tokenisés pour le fine-tuning DistilBERT |
| Intelligence artificielle | Accelerate | 1.16.0 | Entraînement du classifieur de livres |
| Intelligence artificielle | huggingface_hub | 2.8.0 | Publication et téléchargement du modèle de genres |
| Intelligence artificielle | scikit-learn | 1.10.0 | Accuracy, F1 macro et matrice de confusion dans le notebook |
| Intelligence artificielle | Matplotlib | 3.11.2 | Figures d'évaluation enregistrées dans `docs/figures/` |
| Intelligence artificielle | rania-kett/book-genre-distilbert | — | DistilBERT fine-tuné pour le genre des livres |
| Intelligence artificielle | valhalla/distilbart-mnli-12-3 | — | Zero-shot des citations, des produits et des articles |
| Intelligence artificielle | dslim/bert-base-NER | — | Extraction des entités nommées PER, LOC, ORG et MISC |
| Stockage | PostgreSQL 16 (Docker) | 16 | Base des items, des entités et du journal des lancements |
| Stockage | SQLAlchemy Core | 2.1.10 | Requêtes SQL, upsert des items et recherche plein texte |
| Stockage | psycopg2 | 2.9.13 | Connecteur Python vers PostgreSQL |
| API | FastAPI | 0.168.3 | Routes de recherche, de statistiques et de lancement du pipeline |
| API | Uvicorn | 0.58.0 | Serveur ASGI de l'API |
| API | Pydantic | 2.14.4 | Validation des paramètres et des réponses de l'API |
| Dashboard | Streamlit | 1.68.0 | Interface de lancement, de recherche et d'exploration |
| Dashboard | Plotly | 7.2.0 | Graphiques des catégories, de la confiance et des entités |
| Qualité | pytest | 9.2.0 | Tests unitaires et d'intégration |
| Qualité | httpx | 0.29.0 | Client HTTP des tests FastAPI |
| Qualité | GitHub Actions | — | CI : PostgreSQL 16, installation et `pytest -q -m "not slow"` |
| Outils | Docker et Docker Compose | — | Conteneur PostgreSQL 16 et volume persistant |
| Outils | Git et GitHub | — | Versionnement du dépôt et badge des tests |
| Outils | Jupyter | — | Notebook d'évaluation `notebooks/evaluation.ipynb` |
| Outils | Cursor | — | Éditeur utilisé pour le développement |
| Outils | python-dotenv | 1.2.4 | Lecture de `DATABASE_URL`, `API_URL` et `BOOK_MODEL` depuis `.env` |

## Conformité au sujet

| Critère du sujet | Où c'est fait |
| --- | --- |
| Collecte autorisée | `scraper/` : sites d'entraînement, lecture de `robots.txt`, User-Agent identifié |
| Extraction de champs (noms, prix, descriptions, dates de publication) | `scraper/books_spider.py`, `scraper/quotes_playwright.py`, `scraper/quotes_static.py`, `scraper/products_static.py`, `scraper/generic.py`, puis `scraper/clean.py` |
| Requests | `scraper/quotes_static.py`, `scraper/products_static.py`, `scraper/generic.py` |
| Beautiful Soup | `scraper/quotes_static.py`, `scraper/products_static.py` |
| Scrapy | `scraper/books_spider.py` |
| Playwright | `scraper/quotes_playwright.py`, repli JavaScript dans `scraper/generic.py` |
| Hugging Face Transformers (classification et NER) | `nlp/enrich.py`, `nlp/train_classifier.py`, `nlp/labels.py` |
| Pandas | `scraper/clean.py` |
| PostgreSQL | `db/init.sql`, `docker-compose.yml`, `api/store.py` |
| FastAPI | `api/main.py` |
| Dashboard avec recherche | `dashboard/app.py`, `dashboard/views/explorer.py` |
| Pipeline automatisé | `pipeline.py`, `POST /run-pipeline`, `dashboard/views/pipeline_view.py` |

## 3. Répartition des rôles et responsabilités

| Membre | Rôle | Tâches réalisées | Fichiers principaux |
| --- | --- | --- | --- |
| Sabrine (Ishy) | Collecte et nettoyage | Spider Scrapy des livres, Playwright des citations JavaScript, catalogue de 14 sources sur 3 sites, scrapers Requests et Beautiful Soup, adresse libre avec trafilatura, `robots.txt` et protection SSRF, nettoyage Pandas et contrat JSON, tests de collecte, page Observatoire, structure et installation du README. | `scraper/books_spider.py`, `scraper/quotes_playwright.py`, `scraper/sources.py`, `scraper/quotes_static.py`, `scraper/products_static.py`, `scraper/generic.py`, `scraper/run.py`, `scraper/clean.py`, `tests/test_books_spider.py`, `tests/test_clean.py`, `tests/test_sources.py`, `tests/fixtures/book.html`, `tests/fixtures/quotes.html`, `tests/fixtures/products.html`, `dashboard/views/observatoire.py`, `pipeline.py`, `README.md` |
| Rania | Intelligence artificielle | Fine-tuning de DistilBERT sur les genres et publication sur Hugging Face, zero-shot des citations, produits et articles, NER, évaluation comparée (notebook et jeu NER annoté), pages Explorer et Intelligence, sections IA et technologies du README. | `nlp/train_classifier.py`, `nlp/publish_model.py`, `nlp/enrich.py`, `nlp/labels.py`, `notebooks/evaluation.ipynb`, `tests/test_enrich.py`, `tests/test_nlp_enrich.py`, `tests/fixtures/ner_gold.json`, `docs/figures/model_comparison.png`, `docs/figures/confusion_matrix.png`, `docs/figures/ner_labels.png`, `dashboard/views/explorer.py`, `dashboard/views/intelligence.py`, `docs/contract.md`, `data/sample.json`, `README.md` |
| Houda | Base, API, dashboard et CI | Schéma PostgreSQL et Docker, API FastAPI et historique des lancements, architecture et thème du dashboard TRACE, page Pipeline avec choix du site et de la page, statistiques par type, GitHub Actions, release. | `db/init.sql`, `docker-compose.yml`, `api/db.py`, `api/store.py`, `api/main.py`, `dashboard/app.py`, `dashboard/theme.py`, `dashboard/ui.py`, `dashboard/api_client.py`, `dashboard/views/pipeline_view.py`, `.github/workflows/tests.yml`, `tests/test_api.py`, `tests/test_store.py`, `docs/figures/dashboard_1.png`, `docs/figures/dashboard_2.png`, `docs/figures/dashboard_3.png`, `README.md` |

Chaque membre a travaillé sur ses propres branches et a ouvert ses pull requests ; l'historique des commits sur GitHub montre la contribution de chacune.

## Architecture

```mermaid
flowchart LR
    sources[Sources web] --> scrapers[Scrapers]
    scrapers --> nettoyage[Nettoyage Pandas]
    nettoyage --> ia[IA Transformers]
    ia --> postgres[PostgreSQL]
    postgres --> fastapi[FastAPI]
    fastapi --> dashboard[Dashboard Streamlit]
```

Le format de chaque enregistrement est décrit dans [docs/contract.md](docs/contract.md).

## Installation

### Prérequis

- Windows avec Git Bash, ou Linux / macOS
- Python 3.11
- Git
- Docker Desktop lancé
- Environ 3 Go libres pour les modèles Hugging Face, téléchargés automatiquement au premier lancement. Aucun compte Hugging Face n'est nécessaire : le modèle `rania-kett/book-genre-distilbert` est public.

Commandes pour Windows Git Bash, depuis la racine du dépôt :

```bash
python -m venv .venv
source .venv/Scripts/activate
pip install -r requirements.txt
playwright install chromium
cp .env.example .env
docker compose up -d
```

`.env.example` définit `DATABASE_URL`, `API_URL`, `BOOK_MODEL` et `DB_PORT`. Si le port 5432 est déjà pris, changez `DB_PORT` et le port de `DATABASE_URL`.

### Ordre de lancement

1. `docker compose up -d`
2. `python pipeline.py` (le premier lancement est long, le temps de télécharger les modèles ; `python pipeline.py --limit 20` pour un essai rapide)
3. `uvicorn api.main:app --reload`
4. `streamlit run dashboard/app.py` dans un second terminal, puis ouvrir [http://localhost:8501](http://localhost:8501)

### Problèmes fréquents

| Problème | Solution |
| --- | --- |
| WinError 10013 sur le port 8000 | Lancer uvicorn avec `--port 8080` et mettre `API_URL=http://localhost:8080` dans `.env` |
| Port 5432 déjà pris par un PostgreSQL local | Mettre `DB_PORT=55432` dans `.env` et le même port dans `DATABASE_URL`, puis `docker compose down` et `docker compose up -d` |
| Dashboard « API injoignable » | L'API n'est pas lancée, ou `API_URL` ne correspond pas au port |

## Utilisation

Toutes les commandes se lancent depuis la racine, avec l'environnement virtuel activé.

Pipeline complet, ou une source, une adresse libre, un rejeu sans collecte, ou un sous-ensemble :

```bash
python pipeline.py
python pipeline.py --source books_mystery --source quotes_html
python pipeline.py --url https://example.com/article
python pipeline.py --skip-scrape
python pipeline.py --limit 20
```

`--source` est répétable. Sans `--source` ni `--url`, le pipeline collecte `books_all` et `quotes_js`. `--skip-scrape` réutilise `data/clean.json` s'il existe et qu'aucune source ni URL n'est indiquée.

Lister les sources du catalogue :

```bash
python -m scraper.run --list
```

API FastAPI, puis documentation interactive sur [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) :

```bash
uvicorn api.main:app --reload
```

Dashboard Streamlit, qui lit `API_URL` dans `.env` :

```bash
streamlit run dashboard/app.py
```

Tests rapides, sans les tests marqués `slow` :

```bash
pytest -q -m "not slow"
```

## Structure du dépôt

```
scraper/                 Collecte Scrapy, Playwright, Requests et nettoyage Pandas
nlp/                     Classification, NER, entraînement et publication du modèle
notebooks/               Notebook d'évaluation des modèles
db/                      Schéma PostgreSQL exécuté au premier démarrage Docker
api/                     API FastAPI, connexion SQLAlchemy et enregistrement des items
dashboard/               Application Streamlit TRACE
docs/                    Contrat JSON et figures d'évaluation
data/                    Jeu d'exemple ; les collectes brutes vont dans data/raw/
tests/                   Tests pytest et fixtures HTML
.github/workflows/       Workflow GitHub Actions Tests
pipeline.py              Enchaîne collecte, enrichissement et stockage
docker-compose.yml       Conteneur PostgreSQL 16
requirements.txt         Dépendances Python
.env.example             Variables d'environnement à copier vers .env
pytest.ini               Configuration pytest et marqueur slow
```

## Éthique et légalité

- Les sources du catalogue sont des sites d'entraînement au scraping : [books.toscrape.com](https://books.toscrape.com/), [quotes.toscrape.com](https://quotes.toscrape.com/) et [webscraper.io](https://webscraper.io/test-sites/e-commerce/allinone).
- `robots.txt` est vérifié dans le code avant la collecte.
- Chaque scraper s'identifie avec le User-Agent `ai-web-scraping-pipeline/1.0 (projet etudiant; https://github.com/hudaa-a/ai-web-scraping-pipeline)`.
- Une pause d'au moins 0,5 s sépare les requêtes paginées.
- Sur webscraper.io, les liens de pagination `?page=` et les fiches `/test-sites/product/` ne sont jamais suivis.
- Une adresse libre passe par `check_url` : seuls HTTP et HTTPS publics sont acceptés ; les réseaux privés, locaux, lien-local et réservés sont refusés.
- Le pipeline collecte des contenus publics de catalogue. Il ne collecte ni compte, ni e-mail, ni autre donnée personnelle d'utilisateur.

## Collecte et nettoyage

Le catalogue `scraper/sources.py` contient 14 sources. Sans `--source` ni `--url`, la collecte utilise `books_all` et `quotes_js`.

| Clé | Site | Page | Technique | Type |
| --- | --- | --- | --- | --- |
| `books_all` | Books to Scrape | Tout le catalogue | Scrapy, HTML statique paginé | `book` |
| `books_mystery` | Books to Scrape | Mystery | Scrapy, HTML statique paginé | `book` |
| `books_travel` | Books to Scrape | Travel | Scrapy, HTML statique paginé | `book` |
| `books_scifi` | Books to Scrape | Science Fiction | Scrapy, HTML statique paginé | `book` |
| `books_poetry` | Books to Scrape | Poetry | Scrapy, HTML statique paginé | `book` |
| `books_history` | Books to Scrape | History | Scrapy, HTML statique paginé | `book` |
| `quotes_js` | Quotes to Scrape | Version JavaScript | Playwright, citations rendues en JavaScript | `quote` |
| `quotes_html` | Quotes to Scrape | Version HTML | HTML statique, citations déjà présentes | `quote` |
| `quotes_scroll` | Quotes to Scrape | Défilement infini | API JSON, chargement au défilement | `quote` |
| `quotes_love` | Quotes to Scrape | Tag love | HTML statique, citations déjà présentes | `quote` |
| `quotes_humor` | Quotes to Scrape | Tag humor | HTML statique, citations déjà présentes | `quote` |
| `products_laptops` | Web Scraper (e-commerce) | Ordinateurs portables | HTML e-commerce, fiches produits | `product` |
| `products_tablets` | Web Scraper (e-commerce) | Tablettes | HTML e-commerce, fiches produits | `product` |
| `products_phones` | Web Scraper (e-commerce) | Téléphones | HTML e-commerce, fiches produits | `product` |

Le mode adresse libre (`--url`, `scraper/generic.py`) collecte une page publique comme article. `check_url` n'accepte que HTTP ou HTTPS, résout le DNS et refuse les adresses privées, locales, lien-local ou réservées. `robots.txt` est lu avec le User-Agent du projet : 200 applique les règles, 404 ou 410 autorise tout, 401, 403 ou une erreur réseau refuse la collecte. Seul le HTML est accepté, dans la limite de 5 Mo. L'URL après redirection est revérifiée. Le texte, le titre, l'auteur et la date sont extraits avec trafilatura. Si le texte fait moins de 200 caractères, Playwright recharge la page ; en dessous de ce seuil, la collecte échoue. La description est tronquée à 20 000 caractères.

`scraper/clean.py` produit le contrat JSON avec Pandas :

- Les textes sont normalisés en NFKC, le suffixe `...more` est retiré, les espaces sont réduits. Si les 40 premiers caractères d'une description réapparaissent plus loin, seul le texte à partir de la seconde occurrence est conservé.
- Le prix est le premier nombre trouvé dans `price_raw` (ou `price`), converti en float ; sinon `null`. Les symboles `£` et `$` sont ignorés.
- La note devient un entier de 1 à 5 : `One`…`Five` pour les livres, ou une valeur déjà numérique. Hors de cet intervalle, elle vaut `null`.
- `in_stock` est vrai si le texte contient `In stock`. Pour un produit ou un article, il reste `null`.
- Les dates sont converties en `AAAA-MM-JJ` (`AAAA-MM-JJ`, `JJ/MM/AAAA`, `AAAA/MM/JJ`, `JJ-MM-AAAA`, puis lecture Pandas). Une date illisible devient `null`.
- Les lignes sans `url`, `title` ou `description` sont supprimées. Les doublons sont retirés d'abord par `url`, puis par le couple (`type`, `description`).
- L'identifiant est les 16 premiers caractères du SHA-1 de l'URL. `category`, `category_score` et `entities` restent vides jusqu'à l'enrichissement.

`data/clean.json` contient actuellement 1 250 enregistrements :

| Source | Enregistrements |
| --- | --- |
| `books.toscrape.com` | 998 |
| `webscraper.io` | 137 |
| `quotes.toscrape.com` | 114 |
| `en.wikipedia.org` | 1 |

## Intelligence artificielle

L'enrichissement (`nlp/enrich.py`) classe chaque enregistrement et extrait des entités nommées. Quatre tâches de classification sont prévues, plus la NER.

| Tâche | Type | Approche | Labels |
| --- | --- | --- | --- |
| Genre des livres | `book` | DistilBERT fine-tuné, publié sur Hugging Face : [rania-kett/book-genre-distilbert](https://huggingface.co/rania-kett/book-genre-distilbert) | Childrens, Fantasy, Fiction, Food and Drink, Historical Fiction, Mystery, Nonfiction, Romance, Sequential Art, Young Adult |
| Thème des citations | `quote` | Zero-shot `valhalla/distilbart-mnli-12-3` | love, inspirational, life, humor, books, friendship, truth |
| Usage des produits | `product` | Zero-shot `valhalla/distilbart-mnli-12-3` | gaming, business and office, student and budget, multimedia and entertainment, portable and lightweight |
| Sujet des articles | `article` | Zero-shot `valhalla/distilbart-mnli-12-3` | technology, science, politics, business and economy, health, sports, culture and arts, education |

Le classifieur de livres part de `distilbert-base-uncased`. Il est entraîné sur 504 livres dont le genre du site est assez fréquent (au moins 25 exemples), avec un split 80/20 et la graine 42. `BOOK_MODEL` dans `.env` pointe vers le modèle publié. Si le dossier local `models/` est absent, le pipeline classe les livres en zero-shot avec les genres de repli de `nlp/labels.py`.

La NER utilise [dslim/bert-base-NER](https://huggingface.co/dslim/bert-base-NER). Le texte est découpé en morceaux de 1 500 caractères. Les entités dont le score est inférieur à 0,80 sont écartées, et au plus 30 entités sont conservées. Les labels sont PER, LOC, ORG et MISC.

Exemple d'un produit enrichi, lu sur l'API locale (`GET /items?type=product&limit=1`, puis `GET /items/00690c2a10449b40`) :

```json
{
  "id": "00690c2a10449b40",
  "url": "https://webscraper.io/test-sites/e-commerce/allinone/product/24",
  "source": "webscraper.io",
  "type": "product",
  "title": "Galaxy Note 10.1",
  "description": "10.1\", 32GB, Black",
  "price": 587.99,
  "rating": 2,
  "in_stock": null,
  "author": null,
  "site_category": "tablets",
  "tags": ["6 reviews"],
  "published_date": null,
  "scraped_at": "2026-12-20T16:46:44.933344+00:00",
  "category": "multimedia and entertainment",
  "category_score": 0.48919818,
  "entities": [
    {
      "text": "Black",
      "label": "MISC",
      "score": 0.927
    }
  ]
}
```

Le zero-shot classe ce produit en `multimedia and entertainment` (score 0,489). La NER retient une seule entité au-dessus du seuil 0,80 : `Black` (`MISC`, 0,927).

### Comparaison des modèles

Sur le même jeu de test de 101 livres, le notebook compare trois approches :

| Approche | Accuracy | F1 macro |
| --- | --- | --- |
| Classe majoritaire | 0.217822 | 0.035772 |
| Zero-shot distilbart-mnli | 0.326733 | 0.236042 |
| DistilBERT fine-tuné | 0.673267 | 0.570645 |

![Comparaison des approches de classification](docs/figures/model_comparison.png)

![Matrice de confusion DistilBERT fine-tuné](docs/figures/confusion_matrix.png)

Le zero-shot des citations, évalué sur 40 citations dont le premier tag appartient aux thèmes candidats, atteint une accuracy de 0,350.

### NER sur le jeu annoté

Le jeu `tests/fixtures/ner_gold.json` contient 3 textes et 13 entités. Une prédiction est juste si le texte (en minuscules) et le label correspondent.

| Label | Précision | Rappel | F1 | Support |
| --- | --- | --- | --- | --- |
| LOC | 1.0 | 1.0 | 1.0 | 6 |
| ORG | 1.0 | 1.0 | 1.0 | 3 |
| PER | 1.0 | 1.0 | 1.0 | 4 |
| total | 1.0 | 1.0 | 1.0 | 13 |

### Analyse

Le DistilBERT fine-tuné atteint 0,673 d'accuracy et 0,571 de F1 macro, nettement au-dessus de la classe majoritaire (0,218 / 0,036) et du zero-shot (0,327 / 0,236) sur les 101 livres de test. Nonfiction (F1 0,96, 22 livres sur 22) et Food and Drink (F1 0,92, 6 livres sur 6) sont bien reconnus, tandis que Romance n'a qu'un rappel de 0,14 et est souvent prédit Young Adult. Fiction sert souvent de case par défaut pour des polars, et les frontières Childrens, Young Adult et Fantasy se mélangent lorsque les descriptions partagent le même vocabulaire.

Le détail des métriques, des erreurs et des figures se trouve dans [notebooks/evaluation.ipynb](notebooks/evaluation.ipynb).

## Base, API et dashboard

Le schéma est défini dans `db/init.sql` et exécuté au premier démarrage du conteneur PostgreSQL 16.

### Schéma PostgreSQL

Table `items` : un enregistrement du contrat JSON, sans la liste d'entités. Colonnes principales : `id TEXT PRIMARY KEY`, `url TEXT UNIQUE NOT NULL`, `source TEXT`, `type TEXT` avec `CHECK (type IN ('book', 'quote', 'product', 'article'))`, `title TEXT`, `description TEXT`, `price NUMERIC(10, 2)`, `rating SMALLINT` entre 1 et 5, `in_stock BOOLEAN`, `author TEXT`, `site_category TEXT`, `tags TEXT[]`, `published_date DATE`, `scraped_at TIMESTAMPTZ NOT NULL`, `category TEXT`, `category_score REAL`. La colonne générée `search TSVECTOR` est recalculée à chaque écriture : `to_tsvector('english', coalesce(title, '') || ' ' || coalesce(description, '') || ' ' || coalesce(author, ''))`.

Table `entities` : entités d'un item, relation 1-N. Colonnes : `id SERIAL PRIMARY KEY`, `item_id TEXT REFERENCES items (id) ON DELETE CASCADE`, `text TEXT`, `label TEXT`, `score REAL`.

Table `pipeline_runs` : journal des exécutions. Colonnes : `id SERIAL PRIMARY KEY`, `started_at TIMESTAMPTZ DEFAULT now()`, `finished_at TIMESTAMPTZ`, `status TEXT DEFAULT 'running'`, `n_items INTEGER`, `message TEXT`.

Index : `items_search_gin` (GIN sur `search`), `items_category_idx` sur `category`, `items_published_date_idx` sur `published_date`, `entities_item_id_idx` sur `item_id`.

### Routes de l'API

Les routes ci-dessous sont celles de `api/main.py`.

| Méthode | Route | Paramètres | Rôle |
| --- | --- | --- | --- |
| `GET` | `/health` | aucun | Vérifie que PostgreSQL répond et renvoie `{"status": "ok"}`. |
| `GET` | `/items` | `q`, `category`, `type`, `source`, `min_price`, `max_price`, `date_from`, `date_to`, `sort`, `limit`, `offset` | Liste paginée des items, avec filtres et recherche plein texte. |
| `GET` | `/items/{item_id}` | `item_id` | Renvoie un item et ses entités, ou 404 s'il n'existe pas. |
| `GET` | `/sources` | aucun | Regroupe les pages scrapables par site, pour le dashboard. |
| `GET` | `/categories` | aucun | Liste chaque catégorie avec son nombre d'items. |
| `GET` | `/stats` | aucun | Agrège totaux, catégories, types, sources, entités fréquentes et derniers lancements. |
| `POST` | `/run-pipeline` | `skip_scrape`, `sources`, `url` | Lance le pipeline en arrière-plan. Répond **202** quand le lancement démarre, et **422** pour une source inconnue ou une adresse refusée. |

### Dashboard

Observatoire affiche les totaux, les étapes du pipeline, la répartition par source et par type, ainsi que le dernier lancement.

Explorer permet de rechercher, filtrer et ouvrir un item, avec le texte collecté d'un côté et la sortie du modèle de l'autre.

Intelligence présente les modèles, la comparaison des classifieurs, les catégories prédites, la confiance et les entités les plus fréquentes.

Pipeline lance une collecte (site, page ou adresse libre) et affiche l'historique des exécutions.

![Observatoire](docs/figures/dashboard_1.png)

Vue d'ensemble TRACE : pipeline, totaux et répartitions.

![Explorer](docs/figures/dashboard_2.png)

Catalogue filtré sur les produits, avec la fiche du premier résultat.

![Pipeline](docs/figures/dashboard_3.png)

Control room : liste Site ouverte pour choisir une source.

### Intégration continue

`.github/workflows/tests.yml` lance pytest avec un service PostgreSQL à chaque `push` et `pull_request`. Le job `tests` tourne sur `ubuntu-latest`, démarre PostgreSQL 16 (`scraper` / `scraping`, port 5432, healthcheck `pg_isready`), récupère le dépôt, installe Python 3.11, PyTorch CPU puis `requirements.txt`, installe `postgresql-client`, crée les tables avec `db/init.sql`, et exécute `pytest -q -m "not slow"` avec `DATABASE_URL` vers ce service.

## Limites et perspectives

- Les livres, citations et produits n'exposent pas de date de publication : `published_date` reste vide, sauf pour un article dont la page fournit une date.
- Le classifieur de livres DistilBERT atteint environ 0,67 d'accuracy et 0,57 de F1 macro sur le jeu de test du notebook ; les citations, produits et articles sont classés en zero-shot, moins précis.
- La collecte produits se limite aux pages all-in-one de webscraper.io, sans pagination ni fiches détaillées.
- L'enrichissement charge des modèles Hugging Face et peut être long ; `--limit` permet un essai court, et le dashboard exige que PostgreSQL et FastAPI soient déjà lancés.
