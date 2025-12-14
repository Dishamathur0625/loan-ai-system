# agents/sanction_agent.py
from agents.base_agent import BaseRAGAgent

class SanctionAgent(BaseRAGAgent):
    def __init__(self):
        super().__init__(
            name="SanctionAgent",
            prompt_template_path="prompts/sanction.txt",
            rag_namespace="sanction_templates"
        )
