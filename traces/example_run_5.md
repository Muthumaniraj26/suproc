# Trace 5: Professional Search Case

This trace demonstrates the AI agent searching for professionals (specifically a smart contract auditor in South India with an hourly rate under 80). The system compiles the constraint, filters candidates, and recommends Arun Kumar as the best match.

## CLI Execution Command
```bash
python -m suproc_agent.cli "Find a smart contract auditor in South India with rate under 80"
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
INTERPRETED REQUIREMENT: Find professionals matching criteria
---------------------------------------------------------------------------------
HARD CONSTRAINTS:
  - locations: ['South India']
  - certifications: []
  - minimum_capacity: None
  - maximum_delivery_days: None
  - max_rate: 80
---------------------------------------------------------------------------------
PREFERENCES:
---------------------------------------------------------------------------------
PLAN FOLLOWED:
  1. Extract parameters from user request for professional matching.
  2. Search the local database for all active professional records.
  3. Apply strict filter checks for location, certifications, and delivery or rate boundaries.
  6. Calculate weighted compatibility scores (Relevance 30%, Location 20%, Constraints 25%, Capacity/Availability 15%, Reputation 10%).
  7. Sort matches and recommend the top candidate matches.
  8. Run deterministic verification script to audit matched records for expired dates, conflicts, or injection text.
  9. Draft outreach message and format final report for human approval.
---------------------------------------------------------------------------------
RECOMMENDED MATCHES:
  [1] ID: prof_01 | Name: Arun Kumar | Score: 99.8 pts
      Location: Tamil Nadu | Certs: ['Certified Solidity Developer']
      Rate: $75/hr | Availability: available
  [2] ID: prof_02 | Name: Deepika Rao | Score: 99.4 pts
      Location: Karnataka | Certs: ['Figma Professional']
      Rate: $60/hr | Availability: available
  [3] ID: prof_08 | Name: Preeti Reddy | Score: 99.0 pts
      Location: Telangana | Certs: ['React Advanced Cert']
      Rate: $50/hr | Availability: available
---------------------------------------------------------------------------------
MATCH-SCORE BREAKDOWN:
  Entity: prof_01 (Arun Kumar) -> Total: 99.8 pts
    - Relevance: 30.0 pts (Weight: 30.0%)
      Evidence: No specific skills required.
    - Location: 20.0 pts (Weight: 20.0%)
      Evidence: State 'Tamil Nadu' is part of South India region requirement.
    - Hard constraints: 25.0 pts (Weight: 25.0%)
      Evidence: Satisfied 1 of 1 hard parameters.
    - Capacity availability: 15.0 pts (Weight: 15.0%)
      Evidence: Professional is marked 'available'.
    - Reputation: 9.8 pts (Weight: 10.0%)
      Evidence: Star rating of 4.9/5.0 in 'past_ratings' field.
  Entity: prof_02 (Deepika Rao) -> Total: 99.4 pts
    - Relevance: 30.0 pts (Weight: 30.0%)
      Evidence: No specific skills required.
    - Location: 20.0 pts (Weight: 20.0%)
      Evidence: State 'Karnataka' is part of South India region requirement.
    - Hard constraints: 25.0 pts (Weight: 25.0%)
      Evidence: Satisfied 1 of 1 hard parameters.
    - Capacity availability: 15.0 pts (Weight: 15.0%)
      Evidence: Professional is marked 'available'.
    - Reputation: 9.4 pts (Weight: 10.0%)
      Evidence: Star rating of 4.7/5.0 in 'past_ratings' field.
  Entity: prof_08 (Preeti Reddy) -> Total: 99.0 pts
    - Relevance: 30.0 pts (Weight: 30.0%)
      Evidence: No specific skills required.
    - Location: 20.0 pts (Weight: 20.0%)
      Evidence: State 'Telangana' is part of South India region requirement.
    - Hard constraints: 25.0 pts (Weight: 25.0%)
      Evidence: Satisfied 1 of 1 hard parameters.
    - Capacity availability: 15.0 pts (Weight: 15.0%)
      Evidence: Professional is marked 'available'.
    - Reputation: 9.0 pts (Weight: 10.0%)
      Evidence: Star rating of 4.5/5.0 in 'past_ratings' field.
---------------------------------------------------------------------------------
CONSTRAINTS CHECKED:
  - locations
  - certifications
  - minimum_capacity
  - maximum_delivery_days
  - max_rate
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
Subject: Professional Services Collaboration - Arun Kumar

Dear Arun Kumar,

I hope this message finds you well.

We found your profile in our database and are impressed by your expertise in smart contract auditor, solidity, ethereum with a rating of 4.9.

Please let us know your availability to connect.

Best regards,
Project Recruitment Team
---------------------------------------------------------------------------------
VALIDATION STATUS: Passed
CORRECTION ATTEMPTS RUN: 0
HUMAN APPROVAL REQUIRED: YES (Awaiting user approval)
=================================================================================
```
