from typing import Any


class BaseAnalystAgent:
    domain = "general"
    focus_terms: tuple[str, ...] = ()

    def investigate(self, event: dict[str, Any]) -> dict[str, Any]:
        text = f"{event.get('title', '')} {event.get('description', '')}".lower()
        relevance = sum(1 for term in self.focus_terms if term in text)
        confidence = min(1.0, 0.35 + relevance * 0.15)
        return {
            "analyst": self.__class__.__name__,
            "domain": self.domain,
            "confidence": round(confidence, 2),
            "findings": self._findings(event, relevance),
        }

    def _findings(self, event: dict[str, Any], relevance: int) -> list[str]:
        if relevance == 0:
            return [f"No primary {self.domain} signal detected; monitor for secondary impact."]
        return [f"Detected {relevance} {self.domain} signal(s) requiring follow-up."]
