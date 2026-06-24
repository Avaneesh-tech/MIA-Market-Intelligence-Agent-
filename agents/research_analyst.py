from agents.base_analyst import BaseAnalystAgent


class ResearchAnalyst(BaseAnalystAgent):
    domain = "research"
    focus_terms = ("historical", "pattern", "trend", "valuation", "margin", "capex")
