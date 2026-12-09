"""Non-secret owner choices from a server-controlled model catalog."""
from typing import Literal

from pydantic import BaseModel, Field

from backend.config import Settings


class ModelChoice(BaseModel):
    provider: Literal["", "gemini", "groq", "openrouter", "compatible"] = ""
    model: str = Field(default="", max_length=160)
    reviewer_provider: Literal["", "gemini", "groq", "openrouter", "compatible"] = ""
    reviewer_model: str = Field(default="", max_length=160)


def model_catalog(settings):
    options = [{"provider": name, "models": [model], "key_configured": bool(key.get_secret_value())}
               for name, model, key in (("gemini", settings.gemini_model, settings.gemini_api_key),
                                       ("groq", settings.groq_model, settings.groq_api_key),
                                       ("openrouter", settings.openrouter_model, settings.openrouter_api_key))]
    if settings.model_name:
        options.append({"provider": "compatible", "models": [settings.model_name], "key_configured": bool(settings.model_api_key.get_secret_value())})
    if settings.reviewer_model:
        name = settings.reviewer_provider or settings.provider
        for item in options:
            if item["provider"] == name and settings.reviewer_model not in item["models"]:
                item["models"].append(settings.reviewer_model)
    return {"default_provider": settings.provider, "reviewer_provider": settings.reviewer_provider,
            "options": options, "notice": "Configured keys are not evidence of working quota. Choices apply to new investigations; existing routing snapshots remain fixed."}


def validate_choice(settings, choice):
    values = ModelChoice.model_validate(choice).model_dump()
    options = {item["provider"]: item for item in model_catalog(settings)["options"]}
    for provider_field, model_field, fallback in (("provider", "model", settings.provider),
                                                  ("reviewer_provider", "reviewer_model", settings.reviewer_provider or values["provider"] or settings.provider)):
        name = values[provider_field] or fallback
        if values[provider_field] and name not in options:
            raise ValueError("This provider has no approved server model configuration.")
        if values[model_field] and values[model_field] not in options.get(name, {}).get("models", []):
            raise ValueError("Choose a model from this server's approved catalog.")
    return values


def effective_settings(base, choice):
    values = validate_choice(base, choice)
    updates = {}
    provider = values["provider"] or base.provider
    if values["provider"]:
        updates["provider"] = provider
        if provider != "compatible":
            # A legacy key must not silently override an explicit named selection.
            updates["legacy_model_fallback"] = False
    if values["model"]:
        field = {"gemini": "gemini_model", "groq": "groq_model", "openrouter": "openrouter_model", "compatible": "model_name"}[provider]
        updates[field] = values["model"]
    if values["reviewer_provider"]:
        updates["reviewer_provider"] = values["reviewer_provider"]
    selected_reviewer = values["reviewer_provider"] or base.reviewer_provider or provider
    if selected_reviewer != (base.reviewer_provider or base.provider) and not values["reviewer_model"]:
        updates["reviewer_model"] = ""
    if values["reviewer_model"]:
        updates["reviewer_model"] = values["reviewer_model"]
    return base.model_copy(update=updates)


def resolved_choice(base, choice):
    selected = effective_settings(base, choice)
    models = {"gemini": selected.gemini_model, "groq": selected.groq_model,
              "openrouter": selected.openrouter_model, "compatible": selected.model_name}
    def resolve(provider, override=""):
        if provider == "gemini" and selected.legacy_model_fallback and not selected.gemini_api_key.get_secret_value() and selected.model_api_key.get_secret_value() and selected.model_name:
            provider = "compatible"
        return provider, override or models.get(provider, "")
    provider, model = resolve(selected.provider)
    reviewer, review_model = resolve(selected.reviewer_provider or selected.provider, selected.reviewer_model)
    return {"provider": provider, "model": model, "reviewer_provider": reviewer, "reviewer_model": review_model}
