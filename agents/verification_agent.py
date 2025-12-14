# agents/verification_agent.py
from agents.base_agent import BaseRAGAgent

class VerificationAgent(BaseRAGAgent):
    def __init__(self):
        super().__init__(
            name="VerificationAgent",
            prompt_template_path="prompts/verification.txt",
            rag_namespace="kyc_rules"
        )
