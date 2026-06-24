from agents.base_analyst import BaseAnalystAgent


class PolicyAnalyst(BaseAnalystAgent):
    domain = "policy"
    focus_terms = ("rbi", "sebi", "policy", "regulation", "tariff", "budget", "government")
