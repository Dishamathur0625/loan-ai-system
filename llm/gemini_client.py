# llm/gemini_client.py
import google.generativeai as genai
import os
import re
import json
import logging

class GeminiLLM:
    def __init__(self, model="gemini-1.5-flash"):
        self.model_name = model
        self.model = None
        self._init_model()

    def _init_model(self):
        api_key = os.getenv("GEMINI_API_KEY")
        if api_key:
            try:
                genai.configure(api_key=api_key)
                self.model = genai.GenerativeModel(self.model_name)
            except Exception as e:
                logging.warning(f"Failed to configure Gemini LLM client: {e}")
                self.model = None

    def generate(self, prompt: str) -> str:
        # Re-initialize in case key was set dynamically in runtime (e.g. from Streamlit)
        self._init_model()

        if self.model:
            try:
                response = self.model.generate_content(prompt)
                return response.text
            except Exception as e:
                logging.warning(f"Gemini API generation failed: {e}. Switching to simulation fallback.")
        
        return self._generate_fallback(prompt)

    def _generate_fallback(self, prompt: str) -> str:
        """
        Rule-based simulation fallback that parses prompt inputs and returns
        structurally correct JSON matching agent expectations.
        """
        # Default fallback context values
        credit_score = 750
        income = 100000.0
        requested_amount = 50000.0
        tenure = 36
        employment = "Salaried"

        # Regex parsing to extract context values from prompt string
        credit_match = re.search(r"credit_score':\s*(\d+)", prompt)
        if credit_match:
            credit_score = int(credit_match.group(1))

        income_match = re.search(r"income':\s*([\d\.]+)", prompt)
        if income_match:
            income = float(income_match.group(1))

        amount_match = re.search(r"requested_amount':\s*([\d\.]+)", prompt)
        if amount_match:
            requested_amount = float(amount_match.group(1))

        tenure_match = re.search(r"requested_tenure':\s*(\d+)", prompt)
        if tenure_match:
            tenure = int(tenure_match.group(1))

        employment_match = re.search(r"employment':\s*'([^']+)'", prompt)
        if employment_match:
            employment = employment_match.group(1)

        # Detect agent based on specific role headers
        if "Senior Loan Sales Agent" in prompt or "SalesAgent" in prompt or "sales.txt" in prompt:
            monthly_income = income / 12.0
            max_emi = monthly_income * 0.40  # 40% income rule
            
            recommended = min(requested_amount, max_emi * tenure * 0.8)
            recommended = round(recommended, 2)
            
            res = {
                "recommended_amount": recommended,
                "tenure": tenure,
                "reasoning": f"Recommended loan amount of ${recommended:,.2f} for {tenure} months. This keeps the estimated EMI below the bank's maximum DTI cap (40% of monthly income, which is ${max_emi:,.2f})."
            }
            return json.dumps(res, indent=2)

        # Verification Agent JSON Generation
        elif "KYC & Compliance Verification Agent" in prompt or "VerificationAgent" in prompt or "verification.txt" in prompt:
            is_valid = True
            remarks = "KYC documents validated successfully."
            
            if employment.lower() == "unemployed":
                is_valid = False
                remarks = "Identity verified, but applicant reports being Unemployed which violates employment policy."
            elif credit_score < 550:
                is_valid = False
                remarks = "KYC validation failed: Credit rating falls below critical compliance threshold."
            
            res = {
                "kyc_status": "verified" if is_valid else "failed",
                "documents_required": True if credit_score < 720 else False,
                "remarks": remarks
            }
            return json.dumps(res, indent=2)

        # Underwriting Agent JSON Generation
        elif "Automated Credit Underwriting Agent" in prompt or "UnderwritingAgent" in prompt or "underwriting.txt" in prompt:
            monthly_income = income / 12.0
            estimated_monthly_payment = (requested_amount / tenure) * 1.1 # Heuristic with interest
            dti = estimated_monthly_payment / monthly_income

            decision = "Approved"
            conditions = ""
            reason = "Applicant meets all credit risk standards."

            if credit_score < 580 or employment.lower() == "unemployed":
                decision = "Rejected"
                reason = f"Application rejected. Credit score {credit_score} falls below minimum threshold (580) or applicant is unemployed."
            elif credit_score < 650 or dti > 0.45:
                decision = "Conditional"
                conditions = "Requires a creditworthy co-applicant and verification of physical property collateral."
                reason = f"DTI is high ({dti:.1%}) or credit score is fair ({credit_score}). Approved conditionally."
            elif dti > 0.35:
                decision = "Conditional"
                conditions = "Require bank statements for last 12 months to verify secondary cash flows."
                reason = f"DTI is moderate ({dti:.1%})."

            res = {
                "decision": decision,
                "approved_amount": requested_amount if decision != "Rejected" else 0.0,
                "conditions": conditions,
                "reasoning": f"Underwriting Analysis: Credit Tier evaluated for score {credit_score}. Debt-To-Income (DTI) calculated at {dti:.1%}. Final decision: {decision}. {reason}"
            }
            return json.dumps(res, indent=2)

        # Sanction Agent JSON Generation
        elif "Loan Sanction Document Generator" in prompt or "SanctionAgent" in prompt or "sanction.txt" in prompt:
            base_rate = 8.5
            if credit_score < 650:
                base_rate = 11.0
            elif credit_score < 750:
                base_rate = 9.5
                
            monthly_rate = (base_rate / 12.0) / 100.0
            numerator = requested_amount * monthly_rate * ((1 + monthly_rate) ** tenure)
            denominator = ((1 + monthly_rate) ** tenure) - 1
            emi = numerator / denominator if denominator > 0 else 0.0

            res = {
                "loan_id": f"LN-{abs(hash(prompt)) % 900000 + 100000}",
                "final_amount": round(requested_amount, 2),
                "interest_rate": base_rate,
                "tenure": tenure,
                "status": "Sanctioned"
            }
            return json.dumps(res, indent=2)

        # Catch-all default text
        return prompt
