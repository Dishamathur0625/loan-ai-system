# workflow/engine.py
import time
import json
import logging
import re
from datetime import datetime
from models.context import (
    CustomerProfile, ApplicationState, AgentLog,
    SalesOutput, VerificationOutput, UnderwritingOutput, SanctionOutput
)

class LoanWorkflowEngine:
    def __init__(self):
        # Import agents dynamically to avoid circular import issues
        from agents.sales_agent import SalesAgent
        from agents.verification_agent import VerificationAgent
        from agents.underwriting_agent import UnderwritingAgent
        from agents.sanction_agent import SanctionAgent
        
        self.sales = SalesAgent()
        self.verify = VerificationAgent()
        self.underwrite = UnderwritingAgent()
        self.sanction = SanctionAgent()

    def clean_json_string(self, text: str) -> str:
        """Strips markdown code blocks (e.g. ```json ... ```) from LLM output."""
        text = text.strip()
        if text.startswith("```"):
            first_nl = text.find("\n")
            if first_nl != -1:
                text = text[first_nl:]
            if text.endswith("```"):
                text = text[:-3]
        return text.strip()

    def safe_parse_json(self, text: str) -> dict:
        cleaned = self.clean_json_string(text)
        try:
            return json.loads(cleaned)
        except Exception as e:
            logging.error(f"Failed to parse JSON from: {cleaned}. Error: {e}")
            
            # Try parsing key-values using regex as a last resort fallback
            parsed = {}
            for key in ["recommended_amount", "tenure", "reasoning", "kyc_status", 
                        "documents_required", "remarks", "decision", "approved_amount", 
                        "conditions", "loan_id", "final_amount", "interest_rate", "status"]:
                match = re.search(fr'"{key}"\s*:\s*([^,\}}\]]+)', cleaned)
                if match:
                    val = match.group(1).strip().strip('"')
                    if val.lower() == "true":
                        parsed[key] = True
                    elif val.lower() == "false":
                        parsed[key] = False
                    else:
                        try:
                            if "." in val:
                                parsed[key] = float(val)
                            else:
                                parsed[key] = int(val)
                        except ValueError:
                            parsed[key] = val
            return parsed

    def run(self, customer: CustomerProfile) -> ApplicationState:
        # Create initial state
        state = ApplicationState(customer=customer, workflow_status="DRAFT")
        
        # Prepare context dict for legacy agent calls
        context_dict = {
            "customer": customer.model_dump()
        }

        # 1. RUN SALES AGENT
        state.workflow_status = "SALES_EVALUATION"
        query_sales = "suggest loan options"
        prompt_sales = self.sales.build_prompt(context_dict, query_sales)
        
        retrieved_docs_sales = [
            {"content": doc.page_content, "metadata": doc.metadata}
            for doc in self.sales.retriever.retrieve(query_sales)
        ]
        
        raw_sales = self.sales.run(context_dict, query_sales)
        parsed_sales = self.safe_parse_json(raw_sales)
        
        try:
            state.sales = SalesOutput(**parsed_sales)
        except Exception as e:
            logging.warning(f"Sales schema mapping failed: {e}. Using fallback structure.")
            state.sales = SalesOutput(
                recommended_amount=parsed_sales.get("recommended_amount", customer.requested_amount),
                tenure=parsed_sales.get("tenure", customer.requested_tenure),
                reasoning=parsed_sales.get("reasoning", "Failed to parse Sales Agent details.")
            )
            
        state.trace.append(AgentLog(
            agent_name="SalesAgent",
            query=query_sales,
            retrieved_docs=retrieved_docs_sales,
            prompt=prompt_sales,
            raw_output=raw_sales,
            parsed_output=state.sales.model_dump(),
            timestamp=datetime.now().isoformat()
        ))
        
        context_dict["sales"] = raw_sales

        # 2. RUN VERIFICATION AGENT
        state.workflow_status = "VERIFICATION_CHECK"
        query_verify = "verify customer"
        prompt_verify = self.verify.build_prompt(context_dict, query_verify)
        
        retrieved_docs_verify = [
            {"content": doc.page_content, "metadata": doc.metadata}
            for doc in self.verify.retriever.retrieve(query_verify)
        ]
        
        raw_verify = self.verify.run(context_dict, query_verify)
        parsed_verify = self.safe_parse_json(raw_verify)
        
        try:
            state.verification = VerificationOutput(**parsed_verify)
        except Exception as e:
            logging.warning(f"Verification schema mapping failed: {e}.")
            state.verification = VerificationOutput(
                kyc_status=parsed_verify.get("kyc_status", "verified"),
                documents_required=parsed_verify.get("documents_required", False),
                remarks=parsed_verify.get("remarks", "Fallback verification profile check.")
            )
            
        state.trace.append(AgentLog(
            agent_name="VerificationAgent",
            query=query_verify,
            retrieved_docs=retrieved_docs_verify,
            prompt=prompt_verify,
            raw_output=raw_verify,
            parsed_output=state.verification.model_dump(),
            timestamp=datetime.now().isoformat()
        ))
        
        context_dict["verification"] = raw_verify

        # 3. RUN UNDERWRITING AGENT
        state.workflow_status = "UNDERWRITING_DECISION"
        query_underwrite = "credit decision"
        prompt_underwrite = self.underwrite.build_prompt(context_dict, query_underwrite)
        
        retrieved_docs_underwrite = [
            {"content": doc.page_content, "metadata": doc.metadata}
            for doc in self.underwrite.retriever.retrieve(query_underwrite)
        ]
        
        raw_underwrite = self.underwrite.run(context_dict, query_underwrite)
        parsed_underwrite = self.safe_parse_json(raw_underwrite)
        
        try:
            state.underwriting = UnderwritingOutput(**parsed_underwrite)
        except Exception as e:
            logging.warning(f"Underwriting schema mapping failed: {e}.")
            state.underwriting = UnderwritingOutput(
                decision=parsed_underwrite.get("decision", "Rejected"),
                approved_amount=parsed_underwrite.get("approved_amount", 0.0),
                conditions=parsed_underwrite.get("conditions", ""),
                reasoning=parsed_underwrite.get("reasoning", "Failed to parse underwriting output.")
            )
            
        state.trace.append(AgentLog(
            agent_name="UnderwritingAgent",
            query=query_underwrite,
            retrieved_docs=retrieved_docs_underwrite,
            prompt=prompt_underwrite,
            raw_output=raw_underwrite,
            parsed_output=state.underwriting.model_dump(),
            timestamp=datetime.now().isoformat()
        ))
        
        context_dict["underwriting"] = raw_underwrite

        # Check Underwriting Decision
        is_approved = state.underwriting.decision in ["Approved", "Conditional"]
        
        if is_approved:
            # 4. RUN SANCTION AGENT
            state.workflow_status = "SANCTIONED"
            query_sanction = "generate sanction"
            prompt_sanction = self.sanction.build_prompt(context_dict, query_sanction)
            
            retrieved_docs_sanction = [
                {"content": doc.page_content, "metadata": doc.metadata}
                for doc in self.sanction.retriever.retrieve(query_sanction)
            ]
            
            raw_sanction = self.sanction.run(context_dict, query_sanction)
            parsed_sanction = self.safe_parse_json(raw_sanction)
            
            amt = parsed_sanction.get("final_amount", state.underwriting.approved_amount)
            ten = parsed_sanction.get("tenure", customer.requested_tenure)
            rate = parsed_sanction.get("interest_rate", 9.5)
            
            monthly_rate = (rate / 12.0) / 100.0
            denominator = ((1 + monthly_rate) ** ten) - 1
            emi = (amt * monthly_rate * ((1 + monthly_rate) ** ten)) / denominator if denominator > 0 else 0.0
            
            try:
                state.sanction = SanctionOutput(
                    loan_id=parsed_sanction.get("loan_id", f"LN-{abs(hash(raw_sanction)) % 900000 + 100000}"),
                    final_amount=amt,
                    interest_rate=rate,
                    tenure=ten,
                    monthly_emi=round(emi, 2),
                    status=parsed_sanction.get("status", "Sanctioned")
                )
            except Exception as e:
                logging.warning(f"Sanction schema mapping failed: {e}.")
                state.sanction = SanctionOutput(
                    loan_id=f"LN-{abs(hash(raw_sanction)) % 900000 + 100000}",
                    final_amount=amt,
                    interest_rate=rate,
                    tenure=ten,
                    monthly_emi=round(emi, 2),
                    status="Sanctioned"
                )
                
            state.trace.append(AgentLog(
                agent_name="SanctionAgent",
                query=query_sanction,
                retrieved_docs=retrieved_docs_sanction,
                prompt=prompt_sanction,
                raw_output=raw_sanction,
                parsed_output=state.sanction.model_dump(),
                timestamp=datetime.now().isoformat()
            ))
        else:
            state.workflow_status = "REJECTED"

        return state
