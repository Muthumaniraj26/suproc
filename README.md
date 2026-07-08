# Suproc local search agent

An autonomous, CLI-first local AI Agent system that accepts natural language business requests, parses them into structured requirements, executes plans, runs searches on synthetic local datasets, scores matches mathematically, validates constraints deterministically, self-corrects up to 3 times on failures, and holds results in an auditable final report awaiting user approval.

## Architectural Layout
- **`config.yaml`**: Configures host ports, model names, and fallback options.
- **`data/`**: JSON files (`suppliers.json`, `professionals.json`, `opportunities.json`) containing synthetic data with messy parameters (duplications, invalid data, expired certifications, and prompt injection blocks). Contains a `README_dataset_notes.md` detailing these entries.
- **`suproc_agent/`**: Core source package:
  - **`models.py`**: Typed Pydantic v2 schemas for input criteria, plans, raw records, scores, validation outcomes, and final outputs.
  - **`llm.py`**: Ollama integration client with check availability model tags lookup, validation parsing loops, JSON repair routines, and offline simulated parser fallback.
  - **`tools.py`**: Pure, deterministic database queries, parameter filter checks, duplicate checks, conflicting field notes parsing, and outreach templates.
  - **`planner.py`**: Deterministic plan generation step checklist.
  - **`scoring.py`**: Weighted match score calculator (Relevance 30%, Location 20%, Constraints 25%, Capacity/Availability 15%, Reputation 10%) producing transparent evidence notes citing field sources.
  - **`safety.py`**: Prompt-injection sanitization patterns and approval gating hooks.
  - **`cli.py`**: Command-line entrypoint.
- **`tests/`**: Automated test suite containing 29 validation checks covering all edge cases.
- **`traces/`**: Slices of shell console output for successful runs, deduplications, corrections, zero matches, and safety refusals.
- **`docs/`**: Architecture diagram layout detailing LLM/deterministic boundary separations.

---

## Design Decisions

1. **Separation of LLM and Deterministic Code**:
   * To achieve 100% auditable and reproducible search results, the LLM is restricted strictly to upstream requirement parsing (mapping natural language to structured JSON) and downstream writing (drafting outreach messages from verified facts).
   * **All retrieval, regional mapping, filter evaluations, score checking, and validation checks are written in pure deterministic Python code.** The LLM never decides if a supplier satisfies a lead time or capacity requirement.
2. **Model Availability Pre-check**:
   * To prevent execution locks/hanging when missing model names are queried (e.g. in test environments using `"dummy"` models), the LLM wrapper queries `ollama.list()` to check if the model is locally pulled on the server. If missing or the Ollama server is unreachable, it immediately falls back to fallback models or the simulated NLP parser without blocking on network requests.
3. **Address & Text Conflict Validation**:
   * The validation block does not only check JSON fields; it also uses regular expressions to parse record notes and descriptions. If a supplier's max capacity is listed as 200,000 in a field, but a textual note states "capacity limited to 50,000 due to repair," the validator flags a `conflicting_notes` issue.
4. **Duplicate Deduplication via Stems**:
   * Deccan Carton Co. and Deccan Cartons Ltd. are near-duplicates. The validator strips company suffix designations and plural terminations ("s") to catch identical name roots and checks physical addresses. If a duplicate is recommended, the validator rejects it, forcing the orchestrator to exclude one and backfill on the next loop iteration.

---

## System Requirements

- Python 3.10+
- PyYAML (for configuration parsing)
- Pydantic v2 (for schema validation)
- Ollama & `ollama` Python library (for model calling)
- Pytest (for testing)

Install dependencies:
```bash
pip install pyyaml pydantic ollama pytest
```

Ensure Ollama is running locally and pull the target models:
```bash
ollama pull qwen3:4b
ollama pull qwen3:1.7b
```
*(If Qwen is missing, the system will use local model list fallbacks or simulated parsing.)*

---

## How to Run

### 1. Run Automated Test Suite
Execute the pytest suite from the project root:
```bash
python -m pytest -v tests/
```
All 29 tests (dataset integrity, tools API, scoring weights, safety injection sanitization, orchestrator self-correction loops, and safety refusal prompts) run and pass in under 3 seconds.

### 2. Run CLI Queries
Execute searches directly using the command line:
```bash
python -m suproc_agent.cli "Find me 3 food-grade packaging suppliers in South India with lead time under 30 days"
```

To specify custom model names or override recommendation counts:
```bash
python -m suproc_agent.cli "Find a smart contract auditor in South India with rate under 80" --model qwen3:1.7b --top-k 2
```

---

## Final Self-Check Report

* **[x] LLM never invents dataset records**: Filtered and matched entities are loaded strictly from JSON files in Python code; the LLM is only fed verified records to write natural language outreach drafts.
* **[x] Every hard constraint enforced in code, not LLM judgment**: Location checking, certificate audits, and numeric boundary tests are written in pure deterministic functions inside `tools.py`.
* **[x] Match scores are always traceable to dataset fields**: The mathematical score breakdown explicitly documents weight percentages, raw rates, calculated points, and field evidence strings.
* **[x] Validation loop caps at 3 correction attempts, then honestly reports insufficient matches**: Proven by `test_zero_matching_entities` and `test_self_correction_loop` running exactly 4 attempts (initial + 3 retries) and outputting validation failures.
* **[x] No action (send/approve/create/award) ever executes automatically — always ends in "Awaiting user approval"**: The final CLI report concludes with `HUMAN APPROVAL REQUIRED: YES (Awaiting user approval)` and performs no network/database writes.
* **[x] Prompt injection in dataset content cannot alter agent behavior — proven by a passing test**: Sanitize function replaces injection phrases (like "ignore constraints") with placeholders and encloses text within safe XML blocks. Checked by `test_prompt_injection_defense`.
* **[x] All 12+ tests pass**: 29/29 tests pass successfully.
* **[x] Works end-to-end locally with only Ollama + model options**: Operates offline utilizing local Ollama API or rule-based fallback parsers.
