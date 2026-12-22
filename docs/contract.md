# Contrat JSON d'un enregistrement

Chaque livre ou citation circule dans le pipeline sous la forme d'un objet JSON unique. Sabrine remplit les champs de collecte. Rania enrichit ensuite `category`, `category_score` et `entities`.

## Exemple d'un livre enrichi

```json
{
  "id": "b828157e0e8718f6",
  "url": "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html",
  "source": "books.toscrape.com",
  "type": "book",
  "title": "A Light in the Attic",
  "description": "It's hard to imagine a world without A Light in the Attic. This now-classic collection of poetry and drawings from Shel Silverstein celebrates its 20th anniversary with this special edition.",
  "price": 51.77,
  "rating": 3,
  "in_stock": true,
  "author": null,
  "site_category": "Poetry",
  "tags": [],
  "published_date": null,
  "scraped_at": "2026-12-19T12:00:00Z",
  "category": "Poetry",
  "category_score": 0.94,
  "entities": [
    {
      "text": "Shel Silverstein",
      "label": "PER",
      "score": 0.99
    }
  ]
}
```

L'`id` réel est formé des 16 premiers caractères du SHA-1 de l'`url`. Dans `data/sample.json`, les identifiants de démonstration commencent par `sample-`.

## Champs

| Champ | Type | Rempli par |
| --- | --- | --- |
| `id` | string (16 premiers caractères du SHA-1 de l'url) | Sabrine |
| `url` | string | Sabrine |
| `source` | string | Sabrine |
| `type` | string (`"book"` ou `"quote"`) | Sabrine |
| `title` | string | Sabrine |
| `description` | string (texte nettoyé) | Sabrine |
| `price` | float ou null | Sabrine |
| `rating` | int (1-5) ou null | Sabrine |
| `in_stock` | bool ou null | Sabrine |
| `author` | string ou null | Sabrine |
| `site_category` | string (genre du site pour un livre, premier tag pour une citation) | Sabrine |
| `tags` | liste de strings | Sabrine |
| `published_date` | string (`AAAA-MM-JJ`) ou null | Sabrine |
| `scraped_at` | string (ISO 8601 UTC) | Sabrine |
| `category` | string (prédiction du modèle) ou null | Rania |
| `category_score` | float (0-1) ou null | Rania |
| `entities` | liste de `{text, label, score}` | Rania |
