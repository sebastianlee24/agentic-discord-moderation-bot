# Report data

Use the [three existing facts](../011-dbt-analytics/data-model.md) independently. No stored report tables.

## Filters

Apply the same UTC window to each query using `message_created_at`, including for actions and failures. Count back from the successful build time, including the start and excluding the end. All time has no lower bound. Bind the invoking guild ID as text for every `/stats` query.

## Metrics

| Fact | Calculation |
| --- | --- |
| `fct_messages` | Count messages and distinct authors. Peak hour is the UTC hour of day with the most messages across the period. Earliest wins ties. |
| `fct_messages` | Count confirmed assessments and messages with at least one successful moderation action independently. Enforcement rate is moderated messages divided by all observed messages. |
| `fct_messages` | Rank authors with confirmed offenses by offense count descending, then author ID. Include each author’s moderated message count. |
| `fct_messages` | Count preliminary flags, cleared and confirmed assessments. Divide cleared by cleared plus confirmed across all servers. |
| `fct_actions` | Count successful deletions, warning DMs and timeouts by duration. Exclude public replies. |
| `fct_failures` | Count events by layer and available error code, and distinct affected messages overall. Use status when a code is missing. |

An empty denominator gives no rate. Missing and failed assessments never enter the override calculation.
