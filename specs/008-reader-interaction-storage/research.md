# Research — Reader Storage Decisions

| Decision | Rationale | Alternative considered |
| --- | --- | --- |
| Plain SQL with one `aiosqlite` connection and a transaction lock | Async access fits Reader. The driver's queue serializes individual operations. The lock keeps statements from different coroutines out of the same transaction. | An ORM or multiple writer connections adds setup and coordination for four tables. |
| Packaged `schema.sql` applied at startup and versioned with `PRAGMA user_version` | A new installation sets up automatically and the SQL file documents its tables. Create tables, indexes, and version together. A populated database with an unexpected version requires an explicit versioned migration before use. | A manual script has a second setup path. Checking file existence alone misses an empty or incompatible file. |
| Relational fields for facts and JSON for bounded context and tool payloads | Verdicts and delivery outcomes stay easy to query while variable payloads fit without schema changes. | A graph-state blob makes reporting and validation harder. Node-specific tables tie storage to graph structure. |
| Instrument decisions and side effects at their source | Reader sees final state only when invocation returns. Returned agent messages can group several calls and can be missing after an error. Each Discord action needs its own observed outcome, including direct sends and fallback deletion. | Saving only the final state loses partial results. Saving each agent message as a tool row miscounts calls. |
| Capture edits and deletions from raw events | Raw events cover uncached messages. Edit payloads can omit content and bulk deletes carry message IDs. | Cache-dependent events can miss updates to retained messages. |

References for [async connection behavior](https://aiosqlite.omnilib.dev/en/stable/#details), [schema version](https://sqlite.org/pragma.html#pragma_user_version), [foreign keys and cascades](https://sqlite.org/foreignkeys.html), and [Pycord message events](https://docs.pycord.dev/en/v2.8.1/api/events.html#messages).

The configured deployment path and host access still need verification on the deployment host. Local tests use isolated temporary paths.
