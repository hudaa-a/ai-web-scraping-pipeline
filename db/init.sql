-- Schéma PostgreSQL 16 du pipeline de scraping.
-- Exécuté automatiquement au premier démarrage du conteneur
-- (dossier ./db monté sur /docker-entrypoint-initdb.d).

-- Un enregistrement du contrat JSON, sans la liste d'entités.
CREATE TABLE IF NOT EXISTS items (
    id TEXT PRIMARY KEY,
    url TEXT UNIQUE NOT NULL,
    source TEXT,
    type TEXT CHECK (type IN ('book', 'quote', 'product', 'article')),
    title TEXT,
    description TEXT,
    price NUMERIC(10, 2),
    rating SMALLINT CHECK (rating BETWEEN 1 AND 5),
    in_stock BOOLEAN,
    author TEXT,
    site_category TEXT,
    tags TEXT[],
    published_date DATE,
    scraped_at TIMESTAMPTZ NOT NULL,
    category TEXT,
    category_score REAL,
    -- Vecteur de recherche plein texte, recalculé à chaque écriture.
    search TSVECTOR GENERATED ALWAYS AS (
        to_tsvector(
            'english',
            coalesce(title, '') || ' ' || coalesce(description, '') || ' ' || coalesce(author, '')
        )
    ) STORED
);

CREATE INDEX IF NOT EXISTS items_search_gin ON items USING GIN (search);
CREATE INDEX IF NOT EXISTS items_category_idx ON items (category);
CREATE INDEX IF NOT EXISTS items_published_date_idx ON items (published_date);

-- Les entités sont dans une table séparée : un item peut en avoir plusieurs
-- (relation 1-N). Les stocker ici permet de les indexer et de les joindre
-- sans dupliquer les colonnes de l'item, contrairement à une liste JSON.
CREATE TABLE IF NOT EXISTS entities (
    id SERIAL PRIMARY KEY,
    item_id TEXT REFERENCES items (id) ON DELETE CASCADE,
    text TEXT,
    label TEXT,
    score REAL
);

CREATE INDEX IF NOT EXISTS entities_item_id_idx ON entities (item_id);

-- Journal des exécutions du pipeline (collecte, NLP, chargement).
CREATE TABLE IF NOT EXISTS pipeline_runs (
    id SERIAL PRIMARY KEY,
    started_at TIMESTAMPTZ DEFAULT now(),
    finished_at TIMESTAMPTZ,
    status TEXT DEFAULT 'running',
    n_items INTEGER,
    message TEXT
);
