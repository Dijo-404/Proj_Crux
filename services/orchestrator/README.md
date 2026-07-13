# Orchestrator

Owns asynchronous score-job state and the planned LangGraph workflow. It runs
independent agents concurrently, sequences dependent work, and records retries,
timeouts, correlation, and terminal status.

- **Owner:** workflow lead
- **Consumes:** versioned agent API/event contracts
- **Invariant:** repeated messages and commands cannot create duplicate outcomes
