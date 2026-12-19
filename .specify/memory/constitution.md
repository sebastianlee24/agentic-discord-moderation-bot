<!--
Sync Impact Report
- Version change: 1.0.0 to 1.1.0
- Added principle: VI. Proportional Documentation and Testing
- Modified principles: None
- Removed sections: None
- Deferred items: None
-->
# Agentic Discord Moderation Bot Constitution

## Core Principles

### I. Autonomous Moderation

The project MUST develop a Discord bot with AI-assisted capabilities that support
ongoing, autonomous moderation. Feature specifications MUST describe the intended
behavior and the circumstances under which the bot acts.

### II. Measurable AI Behavior

AI features MUST define observable outcomes and an appropriate evaluation approach.
Evaluations MAY use synthetic examples. Model-dependent behavior MUST be assessed
against representative cases as well as relevant deterministic checks.

### III. Privacy and Data Use

Features that process or store Discord data MUST specify their purpose, access,
and retention requirements. Evaluation datasets MAY use synthetic data. Secrets
MUST be supplied through environment-based configuration.

### IV. Simple, Maintainable Implementation

Changes MUST be readable, focused, and consistent with existing project patterns.
New dependencies and architectural complexity MUST serve a defined project need.

### V. Practical Cost

The bot MUST be designed for use in a private Discord server with modest operating
costs. Plans for model calls, storage, and external services MUST consider cost.

### VI. Proportional Documentation and Testing

Specifications, plans, and tasks MUST be concise and proportional to feature
complexity. Include only relevant user stories, requirements, design decisions,
and implementation tasks. Avoid repeating information across documents and keep
supporting artifacts brief. Scalability and production-readiness requirements
MUST be omitted unless explicitly requested.

Verification MUST focus on changed behavior using targeted unit tests and
representative AI evaluations where applicable. Live smoke tests MUST be limited
to changes in external integration behavior or explicit project owner requests.

## Technology and Scope

Python and py-cord are the application stack. LangGraph is the graph orchestration
framework. SQLite for operational storage, DuckDB for analytics, and dbt for data
transformation are the intended data stack, subject to feature planning and review.
The project targets a private server and does not target a public bot release.

## Development Workflow

Features MUST have a reviewed specification and implementation plan before feature
implementation. Existing functionality MUST be documented retrospectively in
bounded specs. Work proceeds in small steps with human review. Features are developed
on separate branches, with a focused session when useful. Verification MUST match the
behavior changed and include relevant tests or evaluations.

## Governance

This constitution guides project specifications, plans, implementation, and review.
Proposed amendments MUST be documented and reviewed by the project owner. Reviews
MUST check applicable principles and record any agreed exceptions. Version changes
follow semantic versioning, with major changes for incompatible principle changes,
minor changes for additions or material expansion, and patch changes for clarifications.

**Version**: 1.1.0 | **Ratified**: 2026-12-16 | **Last Amended**: 2026-12-19
