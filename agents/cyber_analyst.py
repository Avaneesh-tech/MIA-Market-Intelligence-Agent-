from agents.base_analyst import BaseAnalystAgent


class CyberAnalyst(BaseAnalystAgent):
    domain = "cybersecurity"
    focus_terms = ("cyber", "breach", "ransomware", "malware", "outage", "data leak")
