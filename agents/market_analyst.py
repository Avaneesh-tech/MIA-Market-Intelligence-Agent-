from agents.base_analyst import BaseAnalystAgent


class MarketAnalyst(BaseAnalystAgent):
    domain = "market"
    focus_terms = ("rate", "yield", "crude", "commodity", "earnings", "inflation", "flow", "sector")
