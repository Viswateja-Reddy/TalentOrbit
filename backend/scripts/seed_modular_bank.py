"""Split existing curated assessment_questions.json into modular per-skill JSON files.

Creates:
    data/knowledge_base/assessments/<category>/<slug>.json

One authoritative source per skill; preserves all existing IDs and fields.
"""

import json
from pathlib import Path
import re

from core.config import settings

CATEGORY_MAP = {
    # High-demand & core programming
    "Python": "programming",
    "Java": "programming",
    "JavaScript": "programming",
    "C": "programming",
    "C++": "programming",
    "C#": "programming",
    ".NET": "programming",
    "TypeScript": "programming",
    "Bash": "programming",
    # CS Fundamentals
    "Data Structures and Algorithms": "computer_science",
    "Database Management Systems": "computer_science",
    "Operating Systems": "computer_science",
    "Computer Networks": "computer_science",
    "Object-Oriented Programming": "computer_science",
    "Computer Architecture": "computer_science",
    "System Design": "computer_science",
    "Software Engineering": "computer_science",
    # Web Development
    "HTML": "web_development",
    "CSS": "web_development",
    "React.js": "web_development",
    "Node.js": "web_development",
    "Express.js": "web_development",
    "Next.js": "web_development",
    "Tailwind CSS": "web_development",
    "React Native": "web_development",
    "Django": "web_development",
    "Flask": "web_development",
    "FastAPI": "web_development",
    "Spring Boot": "web_development",
    "REST APIs": "web_development",
    "GraphQL": "web_development",
    "HTTP": "web_development",
    "JWT": "web_development",
    "OAuth": "web_development",
    # Databases
    "SQL": "databases",
    "MySQL": "databases",
    "PostgreSQL": "databases",
    "SQLite": "databases",
    "MongoDB": "databases",
    "Redis": "databases",
    "Database Design": "databases",
    "Query Optimization": "databases",
    # AI & ML
    "Machine Learning": "artificial_intelligence",
    "Deep Learning": "artificial_intelligence",
    "Neural Networks": "artificial_intelligence",
    "Natural Language Processing": "artificial_intelligence",
    "Large Language Models": "artificial_intelligence",
    "Retrieval-Augmented Generation": "artificial_intelligence",
    "Generative AI": "artificial_intelligence",
    "Prompt Engineering": "artificial_intelligence",
    "Embeddings": "artificial_intelligence",
    "Vector Databases": "artificial_intelligence",
    "Hugging Face": "artificial_intelligence",
    "PyTorch": "artificial_intelligence",
    "TensorFlow": "artificial_intelligence",
    "Scikit-learn": "artificial_intelligence",
    "Model Evaluation": "artificial_intelligence",
    "Feature Engineering": "artificial_intelligence",
    # Data Science & Math
    "Data Cleaning": "data_science",
    "Data Visualization": "data_science",
    "Excel": "data_science",
    "Linear Algebra": "data_science",
    "Matplotlib": "data_science",
    "NumPy": "data_science",
    "Pandas": "data_science",
    "Power BI": "data_science",
    "Probability": "data_science",
    "Statistics": "data_science",
    "Tableau": "data_science",
    # Cloud & DevOps
    "AWS": "cloud_devops",
    "Azure": "cloud_devops",
    "Google Cloud": "cloud_devops",
    "Docker": "cloud_devops",
    "Kubernetes": "cloud_devops",
    "CI/CD": "cloud_devops",
    "Git": "cloud_devops",
    "GitHub": "cloud_devops",
    "Infrastructure as Code": "cloud_devops",
    "Terraform": "cloud_devops",
    "Linux": "cloud_devops",
    "Monitoring and Logging": "cloud_devops",
    # Cybersecurity
    "Cryptography": "cybersecurity",
    "Cybersecurity Fundamentals": "cybersecurity",
    "Network Security": "cybersecurity",
    "SIEM": "cybersecurity",
    "Web Security": "cybersecurity",
    # Embedded & IoT
    "ARM Architecture": "embedded_systems",
    "Arduino": "embedded_systems",
    "CAN": "embedded_systems",
    "Digital Electronics": "embedded_systems",
    "ESP32": "embedded_systems",
    "Embedded C": "embedded_systems",
    "Embedded Linux": "embedded_systems",
    "Firmware Development": "embedded_systems",
    "I2C": "embedded_systems",
    "MQTT": "embedded_systems",
    "Microcontrollers": "embedded_systems",
    "Microprocessors": "embedded_systems",
    "RTOS": "embedded_systems",
    "Raspberry Pi": "embedded_systems",
    "SPI": "embedded_systems",
    "Sensor Interfacing": "embedded_systems",
    "UART": "embedded_systems",
}


def skill_slug(name: str) -> str:
    if name == ".NET":
        return "dotnet"
    if name == "C#":
        return "csharp"
    if name == "C++":
        return "cpp"
    if name == "CI/CD":
        return "cicd"
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def skill_category(name: str) -> str:
    return CATEGORY_MAP.get(name, "testing_and_professional")


def main() -> None:
    kb: Path = settings.knowledge_base_path
    out_root = kb / "assessments"
    out_root.mkdir(parents=True, exist_ok=True)
    bank = json.loads((kb / "assessment_questions.json").read_text(encoding="utf-8"))

    by_skill: dict[str, list[dict]] = {}
    for q in bank:
        by_skill.setdefault(q["skill"], []).append(q)

    for skill_name, items in sorted(by_skill.items()):
        cat_dir = out_root / skill_category(skill_name)
        cat_dir.mkdir(parents=True, exist_ok=True)
        path = cat_dir / f"{skill_slug(skill_name)}.json"
        path.write_text(json.dumps(items, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"Exported {len(bank)} questions across {len(by_skill)} modular files under {out_root}")


if __name__ == "__main__":
    main()
