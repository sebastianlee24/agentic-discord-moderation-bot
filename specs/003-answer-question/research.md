# Research: Answer Question Verification

- **Decision**: Reuse pytest and inject fake model and search behavior into the existing agent. **Rationale**: deterministic checks avoid network calls and unrelated graph nodes. **Alternative**: full graph tests also exercise triage and synthesis.
- **Decision**: Evaluate the answering agent separately with reviewed synthetic questions. **Rationale**: accuracy, clarity and search decisions require model observations and human judgment. **Alternative**: asserting exact generated prose in unit tests is brittle.
- **Decision**: Treat separate answer/search results as a known contract gap. **Rationale**: the current agent returns messages and synthesis generates a further response. **Alternative**: equating tool messages with the specified graph output would overstate compliance.

