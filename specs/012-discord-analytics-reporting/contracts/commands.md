# Discord reporting commands

Anyone can use all five commands. Each accepts an optional `period` of `7d` (default), `30d`, `90d` or `all`. Post one embed with scope, period and UTC refresh time for everyone in the invoking channel.

| Command | Result |
| --- | --- |
| `/stats activity` | Messages, active authors and peak UTC hour |
| `/stats moderation` | Confirmed offenses, moderated messages, enforcement rate and successful actions by kind and timeout length |
| `/stats authors` | Top 10 authors by confirmed offenses, with moderated message counts |
| `/analytics health` | Observed messages, affected messages, failures by layer and most frequent error codes |
| `/analytics moderation` | Preliminary flags, cleared and confirmed counts, override rate |

`/stats` uses the current server only. Outside a server, privately prompt the user to run it in one. `/analytics` combines all servers without server or author identifiers.

Show “No activity” for an empty period, “No confirmed offenses” for an empty ranking and “N/A” for undefined rates. If the warehouse is unavailable, post a retry message in the channel without database details.
