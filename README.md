# LendAI: Multi-Agent Loan Assessment & Underwriting System

LendAI is an advanced, production-ready **automated risk engine and decision-making system** built using a collaborative multi-agent architecture. It leverages Retrieval-Augmented Generation (RAG) to ground decisions in factual bank policy guidelines, offering a stateful orchestration engine, strict Pydantic schemas, and an interactive Streamlit graphical dashboard.

This project was upgraded to serve as a complete **4th-Year Computer Science / Engineering Capstone Project**, demonstrating key software architecture design patterns, NLP/RAG technologies, and multi-agent coordination.

---

## 🏗️ System Architecture

LendAI uses a **Blackboard Architecture** pattern where multiple specialized agents communicate by updating a central state object. 

```mermaid
graph TD
    A[Interactive UI app.py / CLI main.py] -->|1. Onboard Profile| B[LoanWorkflowEngine]
    B -->|2. Orchestrate sequential execution| C[Agents BaseRAGAgent]
    C -->|3. Query rules namespace| D[SQLiteVectorStore]
    D -->|4. Generate embedding| E[Gemini Embedding API / Local Hashing Fallback]
    D -->|5. Compute cosine similarity| C
    C -->|6. Call LLM for agent reasoning| F[Gemini LLM Client / Simulation Fallback]
    F -->|7. Return JSON response| C
    C -->|8. Structured output| B
    B -->|9. Update ApplicationState| A
```

### Decoupled System Layers:
* **Presentation Layer (`app.py` & `main.py`)**: Handles user interactions, preset test profiles, and document generation outputs.
* **Orchestration Layer (`workflow/engine.py`)**: Governs sequential workflow state transitions (`DRAFT` -> `SALES_EVALUATION` -> `VERIFICATION_CHECK` -> `UNDERWRITING_DECISION` -> `SANCTIONED` / `REJECTED`).
* **Modeling & Validation Layer (`models/context.py`)**: Employs strict Pydantic structures for type-safe data schemas.
* **Storage & Retrieval Layer (`rag/vectorstore.py` & `rag/retriever.py`)**: A local SQLite database managing namespace-isolated policy rules index searches.

---

## 🤖 Core Agents & Responsibilities

1. **Sales Agent (`SalesAgent`)**: Queries `sales_rules` guidelines to recommend optimal loan amounts, interest rates, and amortization tenures.
2. **Verification Agent (`VerificationAgent`)**: Queries `kyc_rules` compliance sheets to perform identity checklists, flag high-risk applicants, and determine documentation requirements.
3. **Underwriting Agent (`UnderwritingAgent`)**: Evaluates credit rating and performs Debt-To-Income (DTI) check thresholds to decide the final credit verdict (Approved, Conditional, Rejected).
4. **Sanction Agent (`SanctionAgent`)**: Generates formal pre-approval sanction clauses and amortization schedules for qualified accounts.

---

## ✨ Key Features & Technical Highlights

* **Local RAG Integration**:Grounds agent prompts in local SQL policy files to prevent AI hallucinations.
* **Mathematical Vector Fallback**: Uses a local Feature-Hashing Vectorizer and cosine-similarity fallback when Gemini API keys are invalid or offline, ensuring 100% runtime reliability.
* **Interactive Dashboard**: Streamlit interface containing pre-loaded customer scenarios, real-time agent trace view accordions, database explorer tools, and downloadable sanction letters.
* **Strict Type Safety**: Decoupled, structured dictionary contexts mapped to validated Pydantic models.

---

## 📂 Project Structure

```text
loan-ai-system/
│
├── agents/                  # Specialized LLM agents
│   ├── base_agent.py        # Base RAG agent definition
│   ├── master_agent.py      # Entry orchestrator wrapper
│   ├── sales_agent.py       # Loan product sales agent
│   ├── verification_agent.py# KYC compliance agent
│   ├── underwriting_agent.py# Credit risk assessment agent
│   └── sanction_agent.py    # Document generation agent
│
├── llm/                     # LLM APIs
│   └── gemini_client.py     # Gemini client with local simulation fallback
│
├── models/                  # Data validations
│   └── context.py           # Pydantic schemas (Customer, Trace, State)
│
├── policies/                # Core BFSI policies (retrieved by RAG)
│   ├── sales_rules.txt
│   ├── kyc_rules.txt
│   ├── underwriting_rules.txt
│   └── sanction_templates.txt
│
├── rag/                     # RAG database layer
│   ├── retriever.py         # Retriever wrapper
│   └── vectorstore.py       # SQLite vector database with cosine similarity
│
├── workflow/                # Workflow orchestrator
│   └── engine.py            # Stateful workflow engine
│
├── app.py                   # Streamlit Web Application Dashboard
├── main.py                  # CLI Orchestrator Demo script
├── seed_vectorstore.py      # Database seeding utility
├── logo.jpg                 # Logo asset
├── requirements.txt         # Project package dependencies
└── README.md                # Project documentation
```

---

## 🚀 Getting Started

### 1. Install Dependencies
Ensure you have Python 3.10+ installed. In your terminal, run:
```bash
pip install -r requirements.txt
```

### 2. Set Up API Credentials (Optional)
LendAI includes automatic simulation fallbacks. However, to run with the live Gemini models, create a `.env` file in the root folder:
```text
GEMINI_API_KEY=your_gemini_api_key_here
```

### 3. Seed the Policy Database
Index the bank guidelines into the SQLite database:
```bash
python seed_vectorstore.py
```

### 4. Execute the Application

#### Run the Web Dashboard:
Launch the interactive dashboard:
```bash
streamlit run app.py
```
Open `http://localhost:8501` in your browser.

#### Run the CLI Demo:
Evaluate the system directly from the terminal console:
```bash
python main.py
```
