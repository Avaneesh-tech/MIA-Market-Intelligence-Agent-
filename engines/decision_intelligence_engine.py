from typing import Any


class DecisionIntelligenceEngine:
    def evaluate(
        self,
        current_event: dict[str, Any],
        impact_analysis: dict[str, Any],
        historical_patterns: list[dict[str, Any]] | None = None,
        portfolio_exposure: dict[str, Any] | None = None,
        market_regime: str | None = None,
    ) -> dict[str, Any]:
        historical_patterns = historical_patterns or []
        portfolio_exposure = portfolio_exposure or {}

        winners = self._rank_exposures(impact_analysis.get("beneficiaries", []) or impact_analysis.get("largest_positive_exposure", []), "conviction_score")
        losers = self._rank_exposures(impact_analysis.get("casualties", []) or impact_analysis.get("largest_negative_exposure", []), "risk_score")
        confidence = self._confidence(current_event, impact_analysis, historical_patterns, portfolio_exposure)
        risk_level = self._risk_level(losers, portfolio_exposure)
        actions = self._recommended_actions(winners, losers, confidence, risk_level, market_regime)

        return {
            "likely_winners": winners,
            "likely_losers": losers,
            "confidence": confidence,
            "historical_support": historical_patterns[:5],
            "recommended_actions": actions,
            "risk_level": risk_level,
        }

    def _rank_exposures(self, items: list[dict[str, Any]], score_key: str) -> list[dict[str, Any]]:
        return sorted(items, key=lambda item: float(item.get(score_key, item.get("impact_score", 0.0))), reverse=True)[:10]

    def _confidence(
        self,
        current_event: dict[str, Any],
        impact_analysis: dict[str, Any],
        historical_patterns: list[dict[str, Any]],
        portfolio_exposure: dict[str, Any],
    ) -> float:
        score = float(current_event.get("confidence", 0.4) or 0.4)
        if impact_analysis:
            score += 0.15
        if historical_patterns:
            score += min(0.2, len(historical_patterns) * 0.04)
        if portfolio_exposure:
            score += 0.1
        return round(max(0.0, min(score, 1.0)), 2)

    def _risk_level(self, losers: list[dict[str, Any]], portfolio_exposure: dict[str, Any]) -> str:
        weighted_risk = sum(float(item.get("risk_score", item.get("impact_score", 0.0))) for item in losers)
        weight_at_risk = float((portfolio_exposure.get("risk_summary") or {}).get("weight_at_risk_pct", 0.0))
        if weighted_risk >= 20 or weight_at_risk >= 25:
            return "HIGH"
        if weighted_risk >= 8 or weight_at_risk >= 10:
            return "MEDIUM"
        return "LOW"

    def _recommended_actions(
        self,
        winners: list[dict[str, Any]],
        losers: list[dict[str, Any]],
        confidence: float,
        risk_level: str,
        market_regime: str | None,
    ) -> list[dict[str, Any]]:
        actions: list[dict[str, Any]] = []
        if losers:
            actions.append(
                {
                    "action": "Review downside exposure and hedge candidates",
                    "evidence": losers[:3],
                    "confidence": confidence,
                    "reasoning": f"Risk level is {risk_level}; top casualties carry the largest weighted exposure.",
                }
            )
        if winners and confidence >= 0.55:
            actions.append(
                {
                    "action": "Prioritize monitoring of likely beneficiaries",
                    "evidence": winners[:3],
                    "confidence": confidence,
                    "reasoning": "Beneficiaries have the highest conviction scores under current event impacts.",
                }
            )
        if market_regime:
            actions.append(
                {
                    "action": "Validate against current market regime",
                    "evidence": [{"market_regime": market_regime}],
                    "confidence": confidence,
                    "reasoning": "Recommendations should be sized by liquidity, volatility, and prevailing regime.",
                }
            )
        return actions
