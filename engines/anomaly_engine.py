from statistics import mean, pstdev


class AnomalyEngine:
    def score(self, current_value: float, history: list[float]) -> dict[str, float | bool]:
        if len(history) < 2:
            return {"z_score": 0.0, "is_anomaly": False}
        baseline = mean(history)
        deviation = pstdev(history)
        if deviation == 0:
            return {"z_score": 0.0, "is_anomaly": False}
        z_score = (current_value - baseline) / deviation
        return {"z_score": round(z_score, 3), "is_anomaly": abs(z_score) >= 2.5}
