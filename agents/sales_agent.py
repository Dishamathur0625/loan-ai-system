# agents/sales_agent.py
from agents.base_agent import BaseRAGAgent

class SalesAgent(BaseRAGAgent):
    def __init__(self):
        super().__init__(
            name="SalesAgent",
            prompt_template_path="prompts/sales.txt",
            rag_namespace="sales_rules"
        )
