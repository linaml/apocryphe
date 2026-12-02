# Apocryphe


[Apocryphe](https://apocryphe.cloud.run) est un jeu littéraire qui confronte des phrases tirées de romans français (XVIe–XXe siècle) à des pastiches générés par un modèle de langage. À chaque tour, le joueur identifie le texte authentique avant de découvrir son auteur, son œuvre et son année de publication.

**[▶ Jouer à Apocryphe](https://apocryphe.cloud.run)**

![Gameplay d'Apocryphe](apocryphe_gameplay.gif)

## Fonctionnement

Le corpus est constitué de 21 œuvres du domaine public récupérées sur Wikisource, nettoyées et découpées en phrases. Pour chaque phrase canonique, un modèle de langage génère un pastiche de longueur comparable, soumis à un contrôle qualité automatique avant d'être stocké en base.

## Stack

**Backend :** Python, FastAPI, SQLite 
**Frontend :** React, TypeScript, Vite  
**IA & déploiement :** Groq API, Docker, Google Cloud Run

## Lancer en local

Prérequis : Python 3.13, Node.js 20, pnpm.

```bash
# Dépendances
pip install -r requirements.txt
cd frontend && pnpm install && cd ..

# Si nécessaire, générer la base et les pastiches (clé API Groq requise)
python ingest_wikisource.py
python populate_ai_pool.py --mode phrase

# Lancer l'API
uvicorn app:app --reload --port 8000

# Dans un autre terminal : lancer le frontend
cd frontend && pnpm dev
```


## Limites

- Une phrase isolée fournit peu de contexte : certaines paires restent difficiles à départager.
- La fidélité stylistique varie selon les auteurs et les œuvres.
- Le découpage automatique peut produire des segments imparfaits, parfois révélateurs de l'origine du texte.

## Contact

[lina.mnemoi@gmail.com](mailto:lina.mnemoi@gmail.com)