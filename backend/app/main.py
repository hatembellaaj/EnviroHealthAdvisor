import logging
import os
from typing import Dict

import httpx
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .schemas import RecommendationRequest, RecommendationResponse
from .services.clients import call_openai, fetch_air_quality, fetch_weather
from .services.rate_limit import RateLimiter, rate_limit_dependency

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("envirohealth")

app = FastAPI(title="EnviroHealth Advisor API", version="0.1.0")

origins = os.getenv("CORS_ORIGINS", "*").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

limiter = RateLimiter(max_requests=60, window_seconds=60)
rate_limit = rate_limit_dependency(limiter)


def fallback_recommendations(language: str) -> Dict[str, str]:
    templates = {
        "fr": {
            "short_term": "Dans les deux prochaines heures, limitez les efforts en extérieur si la pollution est élevée.",
            "today": "Privilégiez des pauses régulières et restez hydraté(e) si les températures montent.",
            "general": "Surveillez la qualité de l'air locale et gardez vos traitements à portée de main.",
        },
        "en": {
            "short_term": "Over the next two hours, reduce outdoor exertion when pollution peaks.",
            "today": "Stay hydrated and schedule breaks if temperatures rise today.",
            "general": "Monitor local air quality and keep your medications close by.",
        },
        "ar": {
            "short_term": "خلال الساعتين القادمتين، قلل الجهد في الخارج إذا كان التلوث مرتفعاً.",
            "today": "حافظ على شرب الماء وخذ فترات راحة إذا ارتفعت الحرارة اليوم.",
            "general": "راقب جودة الهواء المحلية واحتفظ بأدويتك في متناول اليد.",
        },
    }
    return templates.get(language or "fr", templates["fr"])


def build_prompt(payload: RecommendationRequest, weather: Dict, air: Dict) -> str:
    bmi = None
    if payload.height_cm and payload.weight_kg:
        height_m = payload.height_cm / 100
        bmi = round(payload.weight_kg / (height_m**2), 2) if height_m else None

    prompt = [
        "You are Enviro-Health Advisor, a medical-environmental assistant.",
        "Provide recommendations adapted to the patient based on:",
        "1. Patient data",
        "2. Environmental data (weather, pollution, dust, temperature, humidity)",
        "3. Location (city, GPS)",
        "4. The scientific evidence in your vectorized knowledge base",
        "Output must contain 3 sections:",
        "- Recommandations immédiates (2 heures)",
        "- Pour le reste de la journée",
        "- Recommandations générales basées sur les études",
        f"Language of the answer must match: {payload.language or 'fr'}",
        "Patient payload:",
        f"Age: {payload.age}, Sex: {payload.sex}",
        f"Diseases: {', '.join(payload.diseases) if payload.diseases else 'none'}",
        f"Symptoms: {', '.join(payload.symptoms) if payload.symptoms else 'none'}",
        f"Activity: {payload.activity_level}",
        f"Location: {payload.location.city or ''} {payload.location.district or ''} ({payload.location.lat}, {payload.location.lon})",
        f"BMI: {bmi if bmi else 'unknown'}",
        f"Weather snapshot: {weather}",
        f"Air quality snapshot: {air}",
    ]
    return "\n".join(prompt)


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/recommend", response_model=RecommendationResponse, dependencies=[Depends(rate_limit)])
async def recommend(payload: RecommendationRequest):
    if payload.location.lat is None or payload.location.lon is None:
        raise HTTPException(status_code=400, detail="Latitude and longitude are required for recommendations.")

    try:
        weather = await fetch_weather(payload.location.lat, payload.location.lon)
    except httpx.HTTPError as exc:
        logger.warning("Weather API failed: %s", exc)
        weather = {}

    try:
        air_quality = await fetch_air_quality(payload.location.lat, payload.location.lon)
    except httpx.HTTPError as exc:
        logger.warning("Air quality API failed: %s", exc)
        air_quality = {}

    prompt = build_prompt(payload, weather, air_quality)
    ai_response = await call_openai(prompt, payload.language or "fr")

    if ai_response:
        segments = ai_response.split("\n")
        text = " ".join(seg.strip() for seg in segments if seg.strip())
        return RecommendationResponse(
            short_term=text,
            today=text,
            general=text,
            weather=weather,
            air_quality=air_quality,
        )

    default_texts = fallback_recommendations(payload.language or "fr")
    return RecommendationResponse(
        short_term=default_texts["short_term"],
        today=default_texts["today"],
        general=default_texts["general"],
        weather=weather,
        air_quality=air_quality,
    )
