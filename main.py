# main.py
import os
import json
from dotenv import load_dotenv
from agents.master_agent import LoanMasterAgent

# Load environment variables
load_dotenv()

def print_banner(title: str):
    print("\n" + "=" * 60)
    print(f" {title.upper()} ".center(60, "="))
    print("=" * 60)

def main():
    print_banner("LendAI CLI Orchestrator")
    
    # 1. Define default customer context
    context = {
        "customer": {
            "income": 90000.0,
            "employment": "Salaried",
            "credit_score": 780,
            "requested_amount": 35000.0,
            "requested_tenure": 48,
            "existing_debts": 400.0
        }
    }
    
    print(f"Applicant Name      : John Doe (CLI Test)")
    print(f"Annual Income       : ${context['customer']['income']:,.2f}")
    print(f"Employment Status   : {context['customer']['employment']}")
    print(f"Bureau Credit Score : {context['customer']['credit_score']}")
    print(f"Requested Amount    : ${context['customer']['requested_amount']:,.2f}")
    print(f"Requested Tenure    : {context['customer']['requested_tenure']} Months")
    print(f"Existing Debts/EMI  : ${context['customer']['existing_debts']:,.2f}")
    
    print("\nInitializing Loan Master Agent and running workflow...")
    
    master = LoanMasterAgent()
    final_output = master.run(context)
    
    state = final_output.get("workflow_state")
    if not state:
        print("Error: Workflow state could not be resolved.")
        return
        
    print_banner("Agent Traces & Reasoning")
    for log in state.trace:
        print(f"\n[{log.agent_name}] Execution Details:")
        print(f" - Query            : {log.query}")
        print(f" - RAG Source Docs  : {len(log.retrieved_docs)} policy chunks retrieved from database.")
        print(f" - Output JSON      :")
        print(json.dumps(log.parsed_output, indent=4))
        print("-" * 50)
        
    print_banner("Final Assessment Verdict")
    print(f"Workflow Status     : {state.workflow_status}")
    if state.underwriting:
        print(f"Credit Decision     : {state.underwriting.decision}")
        print(f"Approved Amount     : ${state.underwriting.approved_amount:,.2f}")
        print(f"Underwriting Risk   : {state.underwriting.reasoning}")
        if state.underwriting.conditions:
            print(f"Disbursal Cond.     : {state.underwriting.conditions}")
            
    if state.sanction:
        print("\n--- SANCTION TERMS SHEET ---")
        print(f"Loan account ID     : {state.sanction.loan_id}")
        print(f"Interest Rate       : {state.sanction.interest_rate}% p.a.")
        print(f"Monthly EMI         : ${state.sanction.monthly_emi:,.2f}")
        print(f"Loan Status         : {state.sanction.status}")
        
    print("\nTip: To run the interactive LendAI Web Dashboard UI, run:")
    print(" >>> streamlit run app.py")
    print("=" * 60 + "\n")

if __name__ == "__main__":
    main()
