# Analytics decisions

| Decision | Why | Alternative considered |
| --- | --- | --- |
| Use [dbt v2](https://docs.getdbt.com/docs/dbt-versions/dbt-upgrade/upgrading-to-v2) with its [built-in DuckDB adapter](https://docs.getdbt.com/docs/local/connect-data-platform/duckdb-setup). | dbt reads native tables. Only the Spec 010 loader needs the SQLite extension. | The Python adapter workflow requires a separate adapter package. |
| Pass the loader’s absolute warehouse path to the dbt profile. | Both processes open the same file. | A path relative to the profile can open a second database. |
| Use [views for preparation and tables for facts](https://docs.getdbt.com/docs/build/materializations). | Rebuilding from retained history picks up late outcomes cheaply. | Incremental models need change tracking. |
| Count actions and tool calls separately before joining messages. | Two calls and three actions can otherwise produce six rows for one message. | A single flat join inflates counts. |
| Run [dbt build](https://docs.getdbt.com/reference/commands/build) after the loader exits. | Tests follow model dependencies and [DuckDB has one writer process](https://duckdb.org/docs/2.0/connect/concurrency). | An independent timer can overlap ingestion. |
