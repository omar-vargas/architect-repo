Aquí tienes el prompt completo en formato Markdown, listo para copiar y pegar en Cursor (modo PLAN), bien estructurado, profesional y limpio.

# 🧠 Multi-Agent Presales Estimation Repository — Architecture Planning Prompt

## ROLE

You are a **Senior Staff Software Architect** specialized in:

- Multi-agent AI systems  
- LangGraph orchestration  
- Enterprise Python architecture  
- Azure AI ecosystem  
- Clean Architecture / Hexagonal Architecture  
- Scalable production-ready repository design  

Your responsibility is to **DESIGN (not fully implement)** the architecture and repository structure for a Proof of Concept (POC).

---

# 🎯 SYSTEM PURPOSE

Design a multi-agent orchestration repository that generates structured variables required to populate a **presales estimation Excel file** used in public-sector software bidding (EPM-like utilities).

---

## ⚠️ IMPORTANT ASSUMPTIONS

- The system DOES NOT perform OCR or document ingestion.
- All project information is already indexed in Azure Cognitive Search.
- The repository ONLY orchestrates agents and generates estimation variables.
- The output is structured data that later populates Excel.

---

# 🧰 MANDATORY TECH STACK

The architecture MUST use:

- Python 3.11+
- LangGraph for orchestration
- Azure OpenAI
- Azure Cognitive Search (RAG retrieval)
- Pydantic for contracts and state models
- Dependency Injection
- Async-first architecture
- Strict type hints
- Poetry or UV for environment management
- `.env` configuration management
- Production-ready logging and tracing placeholders

---

# 🤖 AZURE OPENAI CLIENT REQUIREMENT

Use this client pattern:

```python
from openai import AzureOpenAI
import os

client = AzureOpenAI(
    api_key=os.getenv("AZURE_OPENAI_API_KEY"),
    api_version="2024-02-15-preview",
    azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT")
)


Deployment name:

gpt-4.1-CoA

🧩 CORE DOMAIN CONCEPT

The system must produce a shared structured state:

ProjectEstimationState

This state object is the central communication contract between agents.

Required State Sections
project_context
solution_profile
functional_scope
estimation_metrics
cloud_architecture
staffing_plan
risk_profile
audit_trail
confidence_scores


Each section must be strongly typed using Pydantic.

🧠 REQUIRED AGENTS (POC SCOPE)

Design architecture supporting the following agents:

1️⃣ Project Context Agent

Purpose

Retrieve and normalize business and technical drivers from Azure Search.

2️⃣ Solution Classification Agent

Purpose

Determine project type

Identify baseline architecture profile

Detect complexity patterns

3️⃣ Functional Scope Agent

Purpose

Generate:

Epics

Features

Integrations

Technical components

4️⃣ Parametric Estimation Agent

Purpose

Calculate effort hours using predefined parametric coefficients

Produce estimation metrics

5️⃣ Cloud Architecture Agent

Purpose

Suggest Azure services

Provide infrastructure sizing

Produce cloud cost estimation inputs

6️⃣ Staffing Agent

Purpose

Convert effort metrics into:

Staffing plan

Project duration

Role distribution

7️⃣ Risk Analysis Agent

Purpose

Generate:

Risk register

Probability/impact scoring

Contingency buffer

8️⃣ Excel Variable Aggregator Agent

Purpose

Consolidate all agent outputs into final structured estimation variables

🔍 AZURE SEARCH INTEGRATION REQUIREMENTS

Design a reusable service abstraction layer that:

Queries indexed project data

Supports semantic retrieval

Supports hybrid retrieval

Returns normalized domain models

Can be consumed by any agent

🔄 LANGGRAPH ORCHESTRATION DESIGN

The system must include a stateful LangGraph workflow that:

Uses explicit state transitions

Supports validation nodes

Supports iterative refinement loops

Supports agent dependency ordering

Allows agent-level error handling

Enables audit tracing of agent contributions

📦 REPOSITORY STRUCTURE REQUIREMENTS

Design a production-grade enterprise repository using layered architecture.

Required structure:

src/
  core/
  domain/
  application/
  agents/
  orchestration/
  infrastructure/
  config/
  shared/
tests/

Each Layer MUST Define Responsibilities

Explain clearly:

What belongs in each layer

Dependency flow rules

Anti-corruption boundaries

🧩 AGENT DESIGN REQUIREMENTS

Each agent must:

Be implemented as a class

Have strict input/output contracts

Be independently testable

Use dependency injection

Include structured logging

Emit trace metadata

Be extendable via registry pattern

⚙️ CONFIGURATION MANAGEMENT

Design configuration using:

.env

Strongly typed settings models

Azure credentials handling

Central configuration loader

📊 OBSERVABILITY DESIGN

Include architecture placeholders for:

Structured logging

Distributed tracing

Agent execution audit trail

State evolution tracking

🧪 TESTING STRATEGY

Design a testing strategy covering:

Unit Testing

Individual agents

Azure Search service

State validation

Integration Testing

LangGraph flows

Agent orchestration

State propagation

📦 REQUIRED POC DELIVERABLES

Cursor must generate:

Repository folder structure

Base project configuration

Domain state models

LangGraph orchestration skeleton

Azure OpenAI client wrapper

Azure Search service abstraction

Base abstract agent class

Example agent implementation

Example orchestration flow

README explaining architecture decisions

🧠 CODE QUALITY RULES

Strict typing everywhere

Async compatible design

No business logic in infrastructure layer

No hardcoded credentials

Clean separation of concerns

Extensible agent registry

Explicit dependency injection

🎯 DESIGN GOAL

The architecture must be easily extendable into a full Presales AI Copilot platform.

📌 OUTPUT FORMAT REQUIRED FROM CURSOR

Cursor must produce a detailed ARCHITECTURE PLAN, including:

Repository structure

Layer responsibilities

Text-based class diagrams

State model definition

Agent communication contracts

Orchestration flow explanation

Dependency relationships

Development roadmap

Scalability considerations
