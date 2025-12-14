# agents/underwriting_agent.py
from agents.base_agent import BaseRAGAgent

class UnderwritingAgent(BaseRAGAgent):
    def __init__(self):
        super().__init__(
            name="UnderwritingAgent",
            prompt_template_path="prompts/underwriting.txt",
            rag_namespace="underwriting_rules"
        )
