from typing import Any


class ForecastEngine:
    def score_probability(self, signals: dict[str, float]) -> dict[str, Any]:
        if not signals:
            return {"probability": 0.0, "drivers": []}
        weighted = sum(max(0.0, min(1.0, value)) for value in signals.values()) / len(signals)
        return {"probability": round(weighted, 3), "drivers": sorted(signals.items(), key=lambda item: item[1], reverse=True)}

    def forecast_named_event(self, name: str, signals: dict[str, float]) -> dict[str, Any]:
        result = self.score_probability(signals)
        result["forecast"] = name
        return result
