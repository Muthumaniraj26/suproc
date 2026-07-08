# Trace 1: Successful Supplier Search (Clean Match)

This trace demonstrates the AI agent successfully parsing a natural language query, building a plan, querying the local dataset, mathematically scoring candidates, deterministically validating them, and drafting a professional outreach template.

## CLI Execution Command
```bash
python -m suproc_agent.cli "Find me 3 food-grade packaging suppliers in South India with lead time under 30 days"
```

## CLI Console Output
```text
INFO:httpx:HTTP Request: GET http://127.0.0.1:11434/api/tags "HTTP/1.1 200 OK"
WARNING:suproc_agent.llm:Ollama server/model call failed: Model 'qwen3:4b' is not pulled or available on local Ollama server.
INFO:suproc_agent.llm:Switching to fallback model: qwen3:1.7b
INFO:httpx:HTTP Request: GET http://127.0.0.1:11434/api/tags "HTTP/1.1 200 OK"
WARNING:suproc_agent.llm:Ollama server/model call failed: Model 'qwen3:1.7b' is not pulled or available on local Ollama server.
INFO:suproc_agent.llm:Using simulated fallback parser.
INFO:suproc_agent.orchestrator:Orchestration Validation Attempt 1...
INFO:suproc_agent.orchestrator:Validation passed successfully.
INFO:httpx:HTTP Request: GET http://127.0.0.1:11434/api/tags "HTTP/1.1 200 OK"
WARNING:suproc_agent.llm:Ollama outreach draft failed: Model 'qwen3:4b' not available on local Ollama.. Using simulated message writer.
=================================================================================
                 SUPROC AI AGENT EXECUTION REPORT
=================================================================================
INTERPRETED REQUIREMENT: Find suppliers matching criteria
---------------------------------------------------------------------------------
HARD CONSTRAINTS:
  - locations: ['South India']
  - certifications: ['food-grade']
  - minimum_capacity: None
  - maximum_delivery_days: 30
---------------------------------------------------------------------------------
PREFERENCES:
---------------------------------------------------------------------------------
PLAN FOLLOWED:
  1. Extract parameters from user request for supplier matching.
  2. Search the local database for all active supplier records.
  3. Apply strict filter checks for location, certifications, and delivery or rate boundaries.
  5. Filter out any supplier exceeding maximum delivery limit of 30 days.
  6. Calculate weighted compatibility scores (Relevance 30%, Location 20%, Constraints 25%, Capacity/Availability 15%, Reputation 10%).
  7. Sort matches and recommend the top candidate matches.
  8. Run deterministic verification script to audit matched records for expired dates, conflicts, or injection text.
  9. Draft outreach message and format final report for human approval.
---------------------------------------------------------------------------------
RECOMMENDED MATCHES:
  [1] ID: sup_05 | Name: Malabar Eco-Pack | Score: 84.4 pts
      Location: Kerala | Certs: ['food-grade']
      Capacity: 200000 units/month | Delivery: 25 days
  [2] ID: sup_01 | Name: Ananda Packaging Solutions | Score: 80.8 pts
      Location: Tamil Nadu | Certs: ['food-grade', 'ISO9001']
      Capacity: 150000 units/month | Delivery: 15 days
  [3] ID: sup_25 | Name: Rayalaseema Polymer | Score: 79.5 pts
      Location: Andhra Pradesh | Certs: ['food-grade']
      Capacity: 140000 units/month | Delivery: 18 days
---------------------------------------------------------------------------------
MATCH-SCORE BREAKDOWN:
  Entity: sup_05 (Malabar Eco-Pack) -> Total: 84.4 pts
    - Relevance: 15.0 pts (Weight: 30.0%)
      Evidence: Category 'packaging' match: True. Materials matched: 0 words.
    - Location: 20.0 pts (Weight: 20.0%)
      Evidence: State 'Kerala' is part of South India region requirement.
    - Hard constraints: 25.0 pts (Weight: 25.0%)
      Evidence: Satisfied 2 of 2 hard parameters.
    - Capacity availability: 15.0 pts (Weight: 15.0%)
      Evidence: Capacity value of 200000/month scaled against baseline.
    - Reputation: 9.4 pts (Weight: 10.0%)
      Evidence: Star rating of 4.7/5.0 in 'rating' field.
  Entity: sup_01 (Ananda Packaging Solutions) -> Total: 80.8 pts
    - Relevance: 15.0 pts (Weight: 30.0%)
      Evidence: Category 'packaging' match: True. Materials matched: 0 words.
    - Location: 20.0 pts (Weight: 20.0%)
      Evidence: State 'Tamil Nadu' is part of South India region requirement.
    - Hard constraints: 25.0 pts (Weight: 25.0%)
      Evidence: Satisfied 2 of 2 hard parameters.
    - Capacity availability: 11.2 pts (Weight: 15.0%)
      Evidence: Capacity value of 150000/month scaled against baseline.
    - Reputation: 9.6 pts (Weight: 10.0%)
      Evidence: Star rating of 4.8/5.0 in 'rating' field.
  Entity: sup_25 (Rayalaseema Polymer) -> Total: 79.5 pts
    - Relevance: 15.0 pts (Weight: 30.0%)
      Evidence: Category 'packaging' match: True. Materials matched: 0 words.
    - Location: 20.0 pts (Weight: 20.0%)
      Evidence: State 'Andhra Pradesh' is part of South India region requirement.
    - Hard constraints: 25.0 pts (Weight: 25.0%)
      Evidence: Satisfied 2 of 2 hard parameters.
    - Capacity availability: 10.5 pts (Weight: 15.0%)
      Evidence: Capacity value of 140000/month scaled against baseline.
    - Reputation: 9.0 pts (Weight: 10.0%)
      Evidence: Star rating of 4.5/5.0 in 'rating' field.
---------------------------------------------------------------------------------
CONSTRAINTS CHECKED:
  - locations
  - certifications
  - minimum_capacity
  - maximum_delivery_days
---------------------------------------------------------------------------------
MISSING INFORMATION:
  None
---------------------------------------------------------------------------------
RISKS / UNCERTAINTIES:
  None
---------------------------------------------------------------------------------
RECOMMENDED NEXT ACTION: Present recommended matches to procurement officer for formal confirmation.
---------------------------------------------------------------------------------
DRAFT OUTREACH MESSAGE:
Subject: Inquiry regarding packaging solutions - Malabar Eco-Pack

Dear Team at Malabar Eco-Pack,

We found your details in our system and noted that you serve Kerala with capacity of 200000 units/month and delivery within 25 days.

Please confirm your current availability for a new order of food-grade packaging. We look forward to your quotation.

Best regards,
Procurement Operations Team
---------------------------------------------------------------------------------
VALIDATION STATUS: Passed
CORRECTION ATTEMPTS RUN: 0
HUMAN APPROVAL REQUIRED: YES (Awaiting user approval)
=================================================================================
```
