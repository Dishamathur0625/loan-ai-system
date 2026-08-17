# agents/master_agent.py
from workflow.engine import LoanWorkflowEngine
from models.context import CustomerProfile

class LoanMasterAgent:
    def __init__(self):
        self.engine = LoanWorkflowEngine()

    def run(self, context: dict) -> dict:
        """
        Runs the full loan assessment workflow.
        Inputs:
            context: A dictionary containing customer information under the "customer" key.
        Returns:
            An updated context dictionary populated with outputs from all running agents.
        """
        customer_data = context.get("customer", {})
        
        # Read or assign sensible defaults for missing keys to avoid crashing on older client calls
        income = float(customer_data.get("income", 50000.0))
        employment = str(customer_data.get("employment", "Salaried"))
        credit_score = int(customer_data.get("credit_score", 700))
        existing_debts = float(customer_data.get("existing_debts", 0.0))
        
        # If requested amount/tenure are not provided, assign realistic default values
        requested_amount = float(customer_data.get("requested_amount", 25000.0))
        requested_tenure = int(customer_data.get("requested_tenure", 36))
        
        # Convert dictionary context to our validated Pydantic model
        profile = CustomerProfile(
            income=income,
            employment=employment,
            credit_score=credit_score,
            existing_debts=existing_debts,
            requested_amount=requested_amount,
            requested_tenure=requested_tenure
        )
        
        # Run workflow engine
        state = self.engine.run(profile)
        
        # Backpopulate context dict with raw LLM outputs to maintain backward compatibility
        context["sales"] = state.trace[0].raw_output
        context["verification"] = state.trace[1].raw_output
        context["underwriting"] = state.trace[2].raw_output
        
        if state.sanction:
            # The 4th item in the trace is the sanction agent
            context["sanction"] = state.trace[3].raw_output
            
        # Expose the state object for UI dashboard access
        context["workflow_state"] = state
        
        return context
