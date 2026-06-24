def analyze_risk(beneficiaries: list[dict], casualties: list[dict]) -> dict:
    positive = sum(float(item.get("conviction_score", 0.0)) for item in beneficiaries)
    negative = sum(float(item.get("risk_score", 0.0)) for item in casualties)
    total = positive + negative
    if total == 0:
        level = "LOW"
    elif negative / total >= 0.65:
        level = "HIGH"
    elif negative / total >= 0.35:
        level = "MEDIUM"
    else:
        level = "LOW"
    return {"risk_level": level, "positive_score": round(positive, 2), "negative_score": round(negative, 2)}
