"""Connexion SQLAlchemy à PostgreSQL."""

import os

from dotenv import load_dotenv
from sqlalchemy import create_engine

# Charge .env s'il existe (DATABASE_URL, etc.).
load_dotenv()

# Même URL que dans .env.example si la variable n'est pas définie.
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://scraper:scraper@localhost:5432/scraping",
)

# pool_pre_ping vérifie la connexion avant de la réutiliser.
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
