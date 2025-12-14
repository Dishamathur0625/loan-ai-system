# agents/master_agent.py
from agents.sales_agent import SalesAgent
from agents.verification_agent import VerificationAgent
from agents.underwriting_agent import UnderwritingAgent
from agents.sanction_agent import SanctionAgent

class LoanMasterAgent:
    def __init__(self):
        self.sales = SalesAgent()
        self.verify = VerificationAgent()
        self.underwrite = UnderwritingAgent()
        self.sanction = SanctionAgent()

    def run(self, context):
        context["sales"] = self.sales.run(context, "suggest loan options")
        context["verification"] = self.verify.run(context, "verify customer")
        context["underwriting"] = self.underwrite.run(context, "credit decision")

        if "Approved" in context["underwriting"]:
            context["sanction"] = self.sanction.run(context, "generate sanction")

        return context
