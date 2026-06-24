from agents.base_analyst import BaseAnalystAgent


class NewsAnalyst(BaseAnalystAgent):
    domain = "news"
    focus_terms = ("breaking", "report", "source", "announcement", "alert")
