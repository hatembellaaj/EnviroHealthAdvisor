# EnviroHealth Advisor – Web App

Application web pour générer des recommandations santé/environnement multilingues. Elle combine un frontend React statique, un backend FastAPI et un reverse proxy Nginx. Les ports évitent les collisions existantes : frontend 4200, backend 5200, proxy 8088.

## Démarrage rapide

```bash
docker compose build
docker compose up -d
```

- Frontend : http://localhost:4200
- Backend : http://localhost:5200
- Proxy : http://localhost:8088 (redirige / vers le frontend et /api vers le backend)

Définissez `OPENAI_API_KEY` si vous souhaitez activer les recommandations générées par OpenAI, sinon des recommandations par défaut sont renvoyées.

## API

`POST /recommend`

```json
{
  "age": 45,
  "sex": "male",
  "diseases": ["asthme"],
  "symptoms": ["essoufflement"],
  "location": { "lat": 36.8, "lon": 10.17, "city": "Tunis" },
  "language": "fr"
}
```

Réponse :

```json
{
  "short_term": "…",
  "today": "…",
  "general": "…",
  "weather": {"temperature": 25},
  "air_quality": {"us_aqi": 55}
}
```

## Sécurité et limites
- Rate limiting global en mémoire (60 requêtes/minute)
- Pas de stockage persistant des données patients
- CORS ouvert par défaut (configurable via `CORS_ORIGINS`)

## Frontend
- React via CDN + Babel, TailwindCSS CDN
- Fichier `i18n.json` pour FR/EN/AR et bouton de changement de langue
- Formulaire : informations patient, IMC, maladies, symptômes, localisation GPS/ville/coordonnées
- Appel du backend via `/api/recommend` (proxifié par Nginx)

## Backend
- FastAPI (uvicorn) sur le port 5200
- Récupération météo et qualité de l'air via Open-Meteo
- Construction d'un prompt structuré conforme au cahier des charges
- Fallback de recommandations locales si l'API OpenAI est absente
