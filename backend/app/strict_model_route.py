"""Reject ambiguous JSON before model and explanation request validation."""
import json

from fastapi import HTTPException
from fastapi.routing import APIRoute

STRICT_PATHS = frozenset({
    "/predict/heart-disease", "/predict/diabetes", "/predict/chronic-kidney-disease",
    "/predict/liver-disease", "/predict/pneumonia", "/predict/stroke-risk",
    "/predict/sepsis", "/predict/disease-drug-safety", "/explain",
    "/predictions/{prediction_id}/explanation",
})


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate field")
        result[key] = value
    return result


def reject_constant(value):
    raise ValueError("nonfinite number")


class StrictModelRoute(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()
        if self.path not in STRICT_PATHS:
            return handler

        async def checked(request):
            media = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
            if not media or media == "application/json" or (media.startswith("application/") and media.endswith("+json")):
                try:
                    raw = await request.body()
                    json.loads(raw, object_pairs_hook=unique_object, parse_constant=reject_constant)
                except (ValueError, UnicodeError, RecursionError):
                    raise HTTPException(422, "Invalid or ambiguous model input.") from None
            return await handler(request)
        return checked
