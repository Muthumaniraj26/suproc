# System Architecture

This document describes the architectural pipeline of the Suproc Local Search Agent. The design separates natural language interpretation and message generation (handled by the LLM) from search, filtering, scoring, and verification (handled by deterministic Python code).

## Architectural Flow Diagram

```mermaid
graph TD
    UserQuery[User Input Query] --> CLI[cli.py CLI Entrypoint]
    CLI --> Orchestrator[orchestrator.py main loop]
    Orchestrator --> LLMParser[llm.py parse_requirement]
    LLMParser --> LLMParseModel[LLM: Natural Language to JSON]
    LLMParseModel --> ParsedJSON[StructuredRequirement JSON]
    ParsedJSON --> Orchestrator
    Orchestrator --> Planner[planner.py builds plan]
    Planner --> PlanSteps[ExecutionPlan steps]
    PlanSteps --> Orchestrator
    
    subgraph Deterministic Core (No LLM Involvement)
        Orchestrator --> ToolSearch[tools.py search_entities]
        ToolSearch --> DB[data/*.json files]
        DB --> ToolCandidates[Candidate Records list]
        ToolCandidates --> ToolFilter[tools.py filter_by_constraints]
        ToolFilter --> FilteredPassed[Passed Candidate IDs]
        FilteredPassed --> Scoring[scoring.py calculate_match_score]
        Scoring --> RankedMatches[Ranked Matches list]
        RankedMatches --> DeterministicValidator[tools.py validate_recommendations]
        DeterministicValidator --> ValidationResult[ValidationResult object]
    end
    
    ValidationResult -- Invalid (Issues found) --> CorrectionLoop[Self-Correction Loop: Exclude Failed & Re-query]
    CorrectionLoop --> ToolSearch
    ValidationResult -- Valid (Matches pass checks) --> ComposeReport[Orchestrator compiles report]
    
    ComposeReport --> LLMWriter[llm.py write_explanation]
    LLMWriter --> LLMWriteModel[LLM: Outreach Draft Writer]
    LLMWriteModel --> OutreachDraft[Outreach Message text]
    OutreachDraft --> ComposeReport
    ComposeReport --> FinalOutput[cli.py outputs FinalReport console text]
    FinalOutput --> HumanGate[Approval Gating: requires_human_approval = True]
```

## Key Architecture Separation

To ensure absolute auditability and reproducibility, the system isolates untrusted LLM generation from deterministic validation:

1. **LLM Parser Gating**: The LLM's only upstream role is parsing the raw natural language string into a structured `StructuredRequirement` Pydantic model.
2. **Deterministic Processing**: Once the requirement object is built, the database searches, geographic regional expansions, numeric constraints (e.g. `<= maximum_delivery_days`, `>= minimum_capacity`), duplication checks, and mathematical match scoring are executed strictly in deterministic Python functions. **No LLM calls are made during search, filtering, scoring, or candidate selection.**
3. **Double Verification**: The proposed matches are vetted by a deterministic validation module that double-checks constraint compliance, audits certifications, checks text fields for prompt injection, and checks notes for conflicting capacities/schedules.
4. **LLM Writer Gating**: The LLM's only downstream role is drafting outreach emails. It is fed only the already-verified, sanitized data records and is strictly prohibited (via system guidelines and sanitizations) from adding unverified claims.
5. **Human Approval**: The system terminates at a gate setting `requires_human_approval = True`. It never automatically triggers any transaction, email send, or database writes.
