# agents/base_agent.py
from llm.gemini_client import GeminiLLM
from rag.retriever import RAGRetriever

class BaseRAGAgent:
    def __init__(self, name, prompt_template_path, rag_namespace):
        self.name = name
        self.llm = GeminiLLM()
        self.retriever = RAGRetriever(rag_namespace)

        with open(prompt_template_path, encoding="utf-8") as f:
            self.prompt_template = f.read()

    def build_prompt(self, context, query):
        docs = self.retriever.retrieve(query)
        knowledge = "\n".join([d.page_content for d in docs])

        return self.prompt_template.format(
            knowledge=knowledge,
            context=context
        )

    def run(self, context, query):
        prompt = self.build_prompt(context, query)
        return self.llm.generate(prompt)
