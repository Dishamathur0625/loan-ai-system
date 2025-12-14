# main.py
from agents.master_agent import LoanMasterAgent

context = {
    "customer": {
        "income": 90000,
        "employment": "Salaried",
        "credit_score": 780
    }
}

master = LoanMasterAgent()
final_output = master.run(context)

print(final_output)
