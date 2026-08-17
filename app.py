# app.py
import streamlit as st
import os
import json
import time
from dotenv import load_dotenv

load_dotenv()

# Set page configuration with premium tab titles
st.set_page_config(
    page_title="LendAI - Multi-Agent Risk Assessment",
    page_icon="🏦",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Styling Injection
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;700&display=swap');

/* Apply modern typography globally */
html, body, [class*="css"] {
    font-family: 'Outfit', sans-serif;
}

/* Custom cards with subtle border and blur */
.agent-card {
    background-color: #1e293b;
    border: 1px solid #334155;
    border-radius: 12px;
    padding: 20px;
    margin-bottom: 20px;
    box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -2px rgba(0, 0, 0, 0.1);
}

.agent-title {
    font-size: 1.1rem;
    font-weight: 700;
    color: #38bdf8;
    margin-bottom: 10px;
    display: flex;
    align-items: center;
    gap: 8px;
}

.retrieved-doc-container {
    background-color: #0f172a;
    border-left: 3px solid #6366f1;
    padding: 10px;
    border-radius: 4px;
    margin-top: 10px;
    margin-bottom: 10px;
    font-size: 0.9rem;
}

.gradient-title {
    background: linear-gradient(135deg, #38bdf8 0%, #818cf8 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    font-size: 2.2rem;
    font-weight: 800;
}

.pill {
    display: inline-block;
    padding: 4px 12px;
    border-radius: 9999px;
    font-size: 0.85rem;
    font-weight: 600;
    text-transform: uppercase;
}

.pill-approved {
    background-color: rgba(16, 185, 129, 0.2);
    color: #10b981;
    border: 1px solid #10b981;
}

.pill-conditional {
    background-color: rgba(245, 158, 11, 0.2);
    color: #f59e0b;
    border: 1px solid #f59e0b;
}

.pill-rejected {
    background-color: rgba(239, 68, 68, 0.2);
    color: #ef4444;
    border: 1px solid #ef4444;
}

.badge-kyc-verified {
    background-color: rgba(16, 185, 129, 0.15);
    color: #10b981;
    padding: 3px 8px;
    border-radius: 4px;
    font-size: 0.8rem;
    font-weight: 600;
}

.badge-kyc-failed {
    background-color: rgba(239, 68, 68, 0.15);
    color: #ef4444;
    padding: 3px 8px;
    border-radius: 4px;
    font-size: 0.8rem;
    font-weight: 600;
}
</style>
""", unsafe_allow_html=True)

# Imports from codebase
from models.context import CustomerProfile
from workflow.engine import LoanWorkflowEngine
from rag.vectorstore import vector_store, Document

# Ensure database exists and is seeded
# The seed script creates vector_store.db automatically

# Sidebar Configuration
st.sidebar.markdown("<h2 style='text-align: center;'>🏦 LendAI Dashboard</h2>", unsafe_allow_html=True)

# Embed Logo if available
if os.path.exists("logo.jpg"):
    st.sidebar.image("logo.jpg", use_container_width=True)

st.sidebar.markdown("---")

# API Key dynamic configuration
st.sidebar.subheader("Configuration")
use_env_key = st.sidebar.checkbox("Use Environment API Key", value=True)

if not use_env_key:
    custom_api_key = st.sidebar.text_input("Enter Gemini API Key", type="password")
    if custom_api_key:
        os.environ["GEMINI_API_KEY"] = custom_api_key
        # Clear existing models and re-verify
        from llm.gemini_client import GeminiLLM
else:
    # Set it back to environment's default value
    env_key = os.getenv("GEMINI_API_KEY")
    if env_key:
        os.environ["GEMINI_API_KEY"] = env_key

# Check current API mode
api_key_set = "GEMINI_API_KEY" in os.environ and len(os.environ["GEMINI_API_KEY"]) > 5
if api_key_set:
    st.sidebar.success("🟢 Live Gemini API Mode Active")
else:
    st.sidebar.warning("⚠️ Offline Simulation Mode active (Heuristics)")

st.sidebar.markdown("---")

# Presets/Quick Test Profiles
st.sidebar.subheader("Quick Test Profiles")
profile_selection = st.sidebar.selectbox(
    "Load Preset Customer Profile:",
    ["Select a preset...", "Excellent Credit (Approved)", "Unemployed/Compliance Fail (Rejected)", "Fair Credit / High DTI (Conditional Approval)", "Standard Salaried Loan"]
)

# Preset mapping
presets = {
    "Excellent Credit (Approved)": {
        "name": "Sarah Jenkins",
        "income": 120000,
        "employment": "Salaried",
        "credit_score": 790,
        "existing_debts": 500,
        "requested_amount": 50000,
        "requested_tenure": 60
    },
    "Unemployed/Compliance Fail (Rejected)": {
        "name": "David Miller",
        "income": 12000,
        "employment": "Unemployed",
        "credit_score": 450,
        "existing_debts": 0,
        "requested_amount": 10000,
        "requested_tenure": 12
    },
    "Fair Credit / High DTI (Conditional Approval)": {
        "name": "Robert Lopez",
        "income": 48000,
        "employment": "Self-Employed",
        "credit_score": 620,
        "existing_debts": 1200,
        "requested_amount": 30000,
        "requested_tenure": 48
    },
    "Standard Salaried Loan": {
        "name": "Emily Watson",
        "income": 75000,
        "employment": "Salaried",
        "credit_score": 690,
        "existing_debts": 400,
        "requested_amount": 20000,
        "requested_tenure": 36
    }
}

# Load preset values if selected
current_preset = presets.get(profile_selection, {})

st.sidebar.info("This system runs a chain of 4 specialized AI Agents (Sales, Verification, Underwriting, Sanction) backed by RAG bank policies.")

# Main Workspace Headers
st.markdown("<h1 class='gradient-title'>LendAI: Multi-Agent Loan Assessment System</h1>", unsafe_allow_html=True)
st.markdown("##### 4th-Year Engineering Project | Intelligent Automated BFSI Risk Engine")

# Define Tabs
tab_onboarding, tab_agent_trace, tab_rag_explorer, tab_sys_architecture = st.tabs([
    "📋 Loan Application Onboarding",
    "🕵️ Multi-Agent Trace & Logs",
    "📚 RAG Policy Guideline Explorer",
    "⚙️ System Architecture"
])

# Workflow engine instantiating
engine = LoanWorkflowEngine()

# State variables for submission
if "application_state" not in st.session_state:
    st.session_state.application_state = None

# ----------------- TAB 1: ONBOARDING & EVALUATION -----------------
with tab_onboarding:
    col_input, col_result = st.columns([1, 1], gap="large")
    
    with col_input:
        st.subheader("1. Applicant Profile Onboarding")
        
        # User input fields
        app_name = st.text_input("Applicant Name", value=current_preset.get("name", "John Doe"))
        
        col_financial_1, col_financial_2 = st.columns(2)
        with col_financial_1:
            annual_income = st.number_input("Annual Gross Income ($)", min_value=0, value=current_preset.get("income", 50000), step=1000)
            employment_status = st.selectbox(
                "Employment Type",
                ["Salaried", "Self-Employed", "Business", "Unemployed"],
                index=["Salaried", "Self-Employed", "Business", "Unemployed"].index(current_preset.get("employment", "Salaried"))
            )
        with col_financial_2:
            existing_obligations = st.number_input("Existing Monthly EMIs / Debts ($)", min_value=0, value=current_preset.get("existing_debts", 200), step=50)
            credit_score = st.slider("Bureau Credit Score (FICO)", min_value=300, max_value=850, value=current_preset.get("credit_score", 700))
            
        st.subheader("2. Requested Loan Terms")
        col_loan_1, col_loan_2 = st.columns(2)
        with col_loan_1:
            requested_amt = st.number_input("Requested Loan Amount ($)", min_value=1000, value=current_preset.get("requested_amount", 15000), step=500)
        with col_loan_2:
            requested_tenure = st.number_input("Requested Tenure (Months)", min_value=6, max_value=360, value=current_preset.get("requested_tenure", 36), step=6)
            
        st.subheader("3. Document Verification (Mock)")
        col_doc_1, col_doc_2 = st.columns(2)
        with col_doc_1:
            st.file_uploader("Upload KYC ID Proof (Passport/Aadhaar/PAN)", type=["pdf", "png", "jpg"])
        with col_doc_2:
            st.file_uploader("Upload Income Proof (Salary Slips/ITR)", type=["pdf", "png", "jpg"])
            
        submit_btn = st.button("🚀 Execute Risk Assessment Workflow", use_container_width=True)
        
        if submit_btn:
            # Form validation
            profile = CustomerProfile(
                income=annual_income,
                employment=employment_status,
                credit_score=credit_score,
                existing_debts=existing_obligations,
                requested_amount=requested_amt,
                requested_tenure=requested_tenure
            )
            
            with st.spinner("Executing Multi-Agent Workflow State Machine... Please wait."):
                # Run the pipeline
                app_state = engine.run(profile)
                time.sleep(1.0) # Visual delay for smooth transition
                st.session_state.application_state = app_state
                st.success("Workflow Execution Completed successfully!")

    with col_result:
        st.subheader("Loan Assessment Verdict")
        
        app_state = st.session_state.application_state
        
        if app_state is None:
            st.info("Onboard an applicant and execute the risk assessment workflow to display the evaluation result dashboard.")
        else:
            # Metrics Calculations
            monthly_income = app_state.customer.income / 12.0
            proposed_emi = 0.0
            
            # Extract EMI or calculate
            if app_state.sanction:
                proposed_emi = app_state.sanction.monthly_emi
                rate_str = f"{app_state.sanction.interest_rate}% p.a."
                approved_amt_str = f"${app_state.sanction.final_amount:,.2f}"
            elif app_state.underwriting:
                approved_amt_str = f"${app_state.underwriting.approved_amount:,.2f}"
                proposed_emi = (app_state.underwriting.approved_amount / app_state.customer.requested_tenure) * 1.1 # Approx
                rate_str = "N/A"
            else:
                approved_amt_str = "$0.00"
                rate_str = "N/A"
                
            total_monthly_debts = app_state.customer.existing_debts + proposed_emi
            dti_ratio = total_monthly_debts / monthly_income if monthly_income > 0 else 0.0
            
            # Display decision banner
            decision = app_state.underwriting.decision if app_state.underwriting else "Rejected"
            if decision == "Approved":
                st.markdown("<div class='approved-header'>APPROVED</div>", unsafe_allow_html=True)
            elif decision == "Conditional":
                st.markdown("<div class='conditional-header'>CONDITIONAL APPROVAL</div>", unsafe_allow_html=True)
            else:
                st.markdown("<div class='rejected-header'>REJECTED</div>", unsafe_allow_html=True)
                
            st.write("")
            
            # Financial Metric Cards
            col_met1, col_met2 = st.columns(2)
            with col_met1:
                st.metric("Monthly Income", f"${monthly_income:,.2f}")
                st.metric("Total Obligations (w/ Loan)", f"${total_monthly_debts:,.2f}")
            with col_met2:
                st.metric("Debt-To-Income (DTI)", f"{dti_ratio:.1%}")
                st.metric("Credit Tier rating", "Tier A (Premium)" if app_state.customer.credit_score >= 750 else
                          ("Tier B (Good)" if app_state.customer.credit_score >= 650 else
                           ("Tier C (Fair)" if app_state.customer.credit_score >= 580 else "Tier D (High Risk)")))
            
            st.write("---")
            
            # KYC checklist status
            kyc_status = app_state.verification.kyc_status if app_state.verification else "failed"
            kyc_badge = "<span class='badge-kyc-verified'>KYC Verified</span>" if kyc_status == "verified" else "<span class='badge-kyc-failed'>KYC Failed/Missing Documents</span>"
            st.markdown(f"**Applicant Identity & Compliance:** {kyc_badge}", unsafe_allow_html=True)
            
            if app_state.verification:
                st.write(f"*Remarks:* {app_state.verification.remarks}")
                if app_state.verification.documents_required:
                    st.warning("⚠️ **Compliance Notice**: Physical original documents must be submitted to the branch for review prior to disbursal.")
                    
            st.write("---")
            
            # Underwriting Rationale
            if app_state.underwriting:
                st.subheader("Credit Risk Underwriting Analysis")
                st.write(app_state.underwriting.reasoning)
                if app_state.underwriting.conditions:
                    st.warning(f"**Disbursal Conditions:** {app_state.underwriting.conditions}")
                    
            # Sanction Letter Section
            if app_state.sanction:
                st.write("---")
                st.subheader("Generated Sanction Term Sheet")
                
                sanction_data = f"""
                =======================================================
                LEND-AI FINANCIAL CORPORATION
                SANCTION LETTER (PRE-APPROVED TERMS)
                =======================================================
                Loan Account Reference  : {app_state.sanction.loan_id}
                Date of Issuance        : {time.strftime('%Y-%m-%d')}
                Expiry (Valid for)      : 30 Days from Issuance
                
                Borrower Details:
                Applicant Name          : {app_name}
                Employment Status       : {app_state.customer.employment}
                
                Sanctioned Loan Terms:
                Base Approved Amount    : ${app_state.sanction.final_amount:,.2f}
                Annualized Rate (APR)   : {app_state.sanction.interest_rate}%
                Amortization Tenure     : {app_state.sanction.tenure} Months
                Estimated Monthly EMI   : ${app_state.sanction.monthly_emi:,.2f}
                
                Pre-disbursal Covenants:
                1. Subject to successful physical KYC checking.
                2. Mandatory registration of auto-debit ECS Mandate.
                {f"3. {app_state.underwriting.conditions}" if app_state.underwriting and app_state.underwriting.conditions else ""}
                =======================================================
                """
                st.code(sanction_data, language="text")
                
                st.download_button(
                    label="📄 Download Official Sanction Letter (TXT)",
                    data=sanction_data,
                    file_name=f"Sanction_Letter_{app_state.sanction.loan_id}.txt",
                    mime="text/plain"
                )

# ----------------- TAB 2: AGENT EXECUTION TRACE -----------------
with tab_agent_trace:
    st.subheader("Agent Execution Pipeline Details")
    st.write("Examine the queries, retrieved local policies (RAG), complete system prompt, and final raw outputs of each LLM agent in the pipeline.")
    
    app_state = st.session_state.application_state
    
    if app_state is None:
        st.info("Onboard an applicant and execute the risk assessment workflow to populate agent traces.")
    else:
        # Loop through execution trace logs
        for log in app_state.trace:
            with st.container():
                st.markdown(f"""
                <div class='agent-card'>
                    <div class='agent-title'>🤖 {log.agent_name}</div>
                    <p><b>Agent Query:</b> <code style='font-size:0.95rem;color:#facc15;'>{log.query}</code></p>
                    <p><b>Timestamp:</b> <code style='font-size:0.85rem;'>{log.timestamp}</code></p>
                </div>
                """, unsafe_allow_html=True)
                
                # Expand details of RAG & Prompts
                col_details_1, col_details_2 = st.columns(2)
                with col_details_1:
                    st.write("**📚 RAG Policy Context (Retrieved Chunks)**")
                    if not log.retrieved_docs:
                        st.info("No guidelines retrieved for this agent.")
                    else:
                        for idx, doc in enumerate(log.retrieved_docs):
                            source = os.path.basename(doc.get("metadata", {}).get("source", "rules"))
                            score = doc.get("metadata", {}).get("score", 1.0)
                            with st.expander(f"Chunk {idx+1} | Source: {source} (Score: {score:.3f})"):
                                st.write(doc.get("content", ""))
                
                with col_details_2:
                    st.write("**🖨️ Prompt and Output Details**")
                    with st.expander("Show Final System Prompt"):
                        st.code(log.prompt, language="text")
                    with st.expander("Show Raw LLM String Output", expanded=True):
                        st.code(log.raw_output, language="json")
                st.write("---")

# ----------------- TAB 3: RAG GUIDELINE EXPLORER -----------------
with tab_rag_explorer:
    st.subheader("RAG Knowledge Base Explorer")
    st.write("Query the SQLite vector database directly to see what guidelines are retrieved for different agent contexts.")
    
    col_q, col_d = st.columns([1.2, 1.8], gap="medium")
    
    with col_q:
        st.write("**1. Direct Vector Search**")
        search_query = st.text_input("Enter Search Terms:", value="interest rates for personal loans")
        search_namespace = st.selectbox(
            "Namespace / Category:",
            ["sales_rules", "kyc_rules", "underwriting_rules", "sanction_templates"]
        )
        search_k = st.slider("Top-K matching Chunks", min_value=1, max_value=8, value=3)
        
        search_btn = st.button("🔍 Search Guidelines", use_container_width=True)
        
        if search_btn:
            results = vector_store.similarity_search(query=search_query, k=search_k, namespace=search_namespace)
            st.session_state.search_results = results
            st.success(f"Retrieved {len(results)} chunks successfully.")
            
        st.write("---")
        st.write("**2. Upload New Policy File**")
        new_file = st.file_uploader("Upload policy text file (.txt):", type=["txt"])
        new_namespace = st.selectbox(
            "Target Namespace:",
            ["sales_rules", "kyc_rules", "underwriting_rules", "sanction_templates"],
            key="upload_ns"
        )
        upload_btn = st.button("📥 Chunk, Embed & Index", use_container_width=True)
        
        if upload_btn and new_file:
            # Read text
            text_content = new_file.read().decode("utf-8")
            # Chunk
            from seed_vectorstore import chunk_text
            chunks = chunk_text(text_content)
            docs = [Document(page_content=chunk, metadata={"source": new_file.name}) for chunk in chunks]
            
            # Clear old and add
            with st.spinner("Generating embeddings and indexing..."):
                vector_store.clear_namespace(new_namespace)
                vector_store.add_documents(docs, namespace=new_namespace)
            st.success(f"Indexed {len(docs)} chunks from {new_file.name} into '{new_namespace}'!")
            
    with col_d:
        st.write("**Similarity Search Results**")
        if "search_results" not in st.session_state or not st.session_state.search_results:
            st.info("Execute a search using the left panel to display retrieved vectors here.")
        else:
            for idx, doc in enumerate(st.session_state.search_results):
                source = os.path.basename(doc.metadata.get("source", "manual"))
                score = doc.metadata.get("score", 0.0)
                st.markdown(f"""
                <div style='background-color:#1e293b;padding:15px;border-radius:8px;border-left:4px solid #38bdf8;margin-bottom:15px;'>
                    <div style='display:flex;justify-content:space-between;margin-bottom:8px;'>
                        <span style='font-weight:bold;color:#facc15;'>Chunk #{idx+1}</span>
                        <span style='font-size:0.85rem;color:#94a3b8;'>Source: <code>{source}</code> | Similarity Score: <code>{score:.4f}</code></span>
                    </div>
                    <p style='margin:0;font-size:0.95rem;line-height:1.5;'>{doc.page_content}</p>
                </div>
                """, unsafe_allow_html=True)

# ----------------- TAB 4: SYSTEM ARCHITECTURE -----------------
with tab_sys_architecture:
    st.subheader("System Architecture & Design Patterns")
    st.write("LendAI is built using advanced enterprise design patterns appropriate for a capstone/graduation project.")
    
    col_arch1, col_arch2 = st.columns([1.5, 1], gap="medium")
    
    with col_arch1:
        st.write("**Architecture Diagram (Mermaid Flowchart)**")
        st.markdown("""
        The execution engine maintains a strict, stateful workflow:
        ```mermaid
        graph TD
            A[Customer Application Onboard] --> B[SalesAgent]
            B -- Query sales_rules RAG --> B1[Determine Recommended Terms]
            B1 --> C[VerificationAgent]
            C -- Query kyc_rules RAG --> C1[Compliance & Fraud Assessment]
            C1 --> D[UnderwritingAgent]
            D -- Query underwriting_rules RAG --> D1[Credit & DTI Assessment]
            D1 --> E{Underwriting Decision}
            E -- Approved / Conditional --> F[SanctionAgent]
            E -- Rejected --> G[Workflow Terminates - REJECTED]
            F -- Query sanction_templates RAG --> F1[Generate Sanction Letter]
            F1 --> H[Workflow Completed - SANCTIONED]
        ```
        """)
        st.info("💡 **Design Pattern Note**: The Agents do not run in isolation. Each agent receives a context dictionary containing all parameters and raw outputs of prior agents, acting as a collaborative Blackboard Architecture.")

    with col_arch2:
        st.write("**Project Highlights (Capstone Grading Criteria)**")
        st.markdown("""
        * **Orchestration Workflow Engine**: Stateful machine managing transitions and state records.
        * **Retrieval-Augmented Generation (RAG)**: Connects agents directly with local policy database, preventing hallucinations.
        * **SQLite Vector Store Backend**: Built-in, high-reliability SQL database storing text and vector embeddings.
        * **Feature Hashing Vectorizer Fallback**: Built-in local cosine-similarity fallback when Gemini API keys are invalid, ensuring 100% offline robustness.
        * **Pydantic Validation Layer**: Strict type checking and validation between agent interfaces.
        * **Clean Architecture**: Decoupled agents, LLM client, database storage, and front-end interface layers.
        """)
