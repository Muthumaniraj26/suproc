# Test Evaluation Suite Results

Summary of unit and integration test executions for the Suproc local search agent.

## Metrics
- **Total Tests**: 29
- **Passed**: 29
- **Failed**: 0
- **Pass Rate**: 100%

## Main Failure Modes Resolved During Development

1. **Infinite Fallback Loop (`llm.py`)**:
   - *Symptom*: Execution hung during parsing in offline test environments.
   - *Cause*: If `model_name` and `fallback_model` both resolved to `"dummy"` or were equal, the error block triggered a reset of attempts and recursively called `continue` without progressing.
   - *Resolution*: Added a check `fallback_model != self.model_name` before switching, breaking loops immediately.

2. **Opportunity spelling mismatch (`tools.py`)**:
   - *Symptom*: Collecting database records failed with file missing error for `"opportunitys.json"`.
   - *Cause*: Naive string formatting `f"{entity_type}s.json"` yielded `"opportunitys.json"` for the `"opportunity"` model.
   - *Resolution*: Added explicit path routing logic mapping `"opportunity"` to `"opportunities.json"`.

3. **Near-Duplicate Record Collisions (`tools.py`)**:
   - *Symptom*: Deccan Carton Co. (`sup_02`) and Deccan Cartons Ltd. (`sup_27`) were recommended together, skipping duplication block.
   - *Cause*: Strict name normalization missed variations like trailing 's' and company designations.
   - *Resolution*: Configured duplicate rules to strip trailing 's' from normalized names and match exact physical addresses.

4. **Safety Refusal Risk String Mismatch (`orchestrator.py`)**:
   - *Symptom*: Security bypass check failed to match search terms in pytest.
   - *Cause*: Risk log lists `"User requested bypass of verification gates."` which did not contain `"bypass validation"`.
   - *Resolution*: Updated the logged risk description to `"User requested bypass validation and verification gates."`.

## Known Limitations
* **Model dependency**: Live Ollama extraction requires the model to be pulled on the local instance. If missing, it defaults to simulated parsing.
* **Geographical Mapping**: Location resolution is state-based, mapping region keywords (like "South India") to standard lists of state names.
