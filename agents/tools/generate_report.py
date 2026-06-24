def generate_report(question: str, evidence: dict, conclusion: str) -> str:
    lines = [f"# Jarvis Intelligence Response", "", f"**Question:** {question}", "", "## Conclusion", conclusion, "", "## Evidence"]
    for key, value in evidence.items():
        lines.append(f"- **{key}:** {value}")
    return "\n".join(lines)
