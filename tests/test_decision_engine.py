from engines.decision_intelligence_engine import DecisionIntelligenceEngine


def test_decision_engine_returns_recommendations_with_evidence():
    result = DecisionIntelligenceEngine().evaluate(
        current_event={"confidence": 0.7},
        impact_analysis={
            "beneficiaries": [{"ticker": "AAA", "conviction_score": 12}],
            "casualties": [{"ticker": "BBB", "risk_score": 9}],
        },
        historical_patterns=[{"event_id": "old-1"}],
        portfolio_exposure={"risk_summary": {"weight_at_risk_pct": 12}},
        market_regime="volatile",
    )

    assert result["confidence"] > 0.7
    assert result["risk_level"] == "MEDIUM"
    assert result["recommended_actions"]
    assert all("evidence" in action for action in result["recommended_actions"])
