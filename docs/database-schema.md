# Database schema (MySQL 8, created by Django migrations)

| Table | Key columns | Constraints and indexes |
|---|---|---|
| users | email, name, role, password hash | unique(email) |
| matches | id, teams, cycle, last_seq, simulator_enabled | PK string id |
| innings | match, cycle, number, totals, crease | unique(match,cycle,number) |
| balls | match, innings_ref, seq, over/ball, outcome, commentary | unique(match,seq); (match,innings,over_number); (match,cycle,innings,seq) |
| predictions | user, match, cycle, innings, over, bucket | unique(user,match,cycle,innings,over); (user,innings,over); (match,cycle,innings,over) |
| prediction_scores | prediction, actual_runs, points | one-to-one with prediction |
| chat_messages | match, user, text, moderated_by | (match,created_at) |
| moderation_logs | match, user, text, category, source | |
| ai_commentary | ball, status, text, model | one-to-one with ball |
| notifications | match, ball, title, body | one-to-one with ball |
| match_summaries | match, cycle, innings, data (JSON) | unique(match,cycle,innings) |

All tables have `created_at` and `updated_at` (users included). Foreign keys cascade from match.
Django also creates its session and JWT blacklist tables.
