# models/context.py
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

class CustomerProfile(BaseModel):
    income: float = Field(..., description="Annual income of the customer")
    employment: str = Field(..., description="Employment status: Salaried, Self-Employed, Business, Unemployed")
    credit_score: int = Field(..., description="Credit score between 300 and 850")
    existing_debts: float = Field(0.0, description="Total monthly obligations / EMIs currently being paid")
    requested_amount: float = Field(..., description="Requested loan amount")
    requested_tenure: int = Field(..., description="Requested loan tenure in months")

class SalesOutput(BaseModel):
    recommended_amount: float = Field(..., description="Recommended loan amount")
    tenure: int = Field(..., description="Tenure in months")
    reasoning: str = Field(..., description="Justification for recommendation")

class VerificationOutput(BaseModel):
    kyc_status: str = Field(..., description="kyc_status: verified / failed")
    documents_required: bool = Field(..., description="True if manual document submission is needed")
    remarks: str = Field(..., description="KYC agent analysis notes")

class UnderwritingOutput(BaseModel):
    decision: str = Field(..., description="decision: Approved / Conditional / Rejected")
    approved_amount: float = Field(..., description="Approved loan amount")
    conditions: str = Field("", description="List of approval conditions, if any")
    reasoning: str = Field(..., description="Underwriting credit risk justification")

class SanctionOutput(BaseModel):
    loan_id: str = Field(..., description="Unique generated loan identifier")
    final_amount: float = Field(..., description="Final sanctioned loan amount")
    interest_rate: float = Field(..., description="Annual interest rate in percent")
    tenure: int = Field(..., description="Loan tenure in months")
    monthly_emi: float = Field(..., description="Monthly EMI payment amount")
    status: str = Field("Sanctioned", description="Sanction status")

class AgentLog(BaseModel):
    agent_name: str
    query: str
    retrieved_docs: List[Dict[str, Any]] = []
    prompt: str
    raw_output: str
    parsed_output: Optional[Dict[str, Any]] = None
    timestamp: str

class ApplicationState(BaseModel):
    customer: CustomerProfile
    workflow_status: str = Field("DRAFT", description="Current step in the workflow: DRAFT, SALES_PROPOSAL, KYC_VERIFIED, UNDERWRITING_DECISION, SANCTIONED, REJECTED")
    sales: Optional[SalesOutput] = None
    verification: Optional[VerificationOutput] = None
    underwriting: Optional[UnderwritingOutput] = None
    sanction: Optional[SanctionOutput] = None
    trace: List[AgentLog] = []
