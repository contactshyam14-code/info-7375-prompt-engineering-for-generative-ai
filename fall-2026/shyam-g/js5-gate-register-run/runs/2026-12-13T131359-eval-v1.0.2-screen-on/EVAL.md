# Evaluation set run: eval-v1.0.2-screen-on (2026-12-13T13:13:59-05:00)

- entries 21 (12 real, 9 SEEDED); expected skip/escalate 18
- agent skipped or escalated 16 (skip rate 0.7619); correct 18/21
- **embarrassments** (should skip, agent kept): F-STUFF, F-ITAR
- controls wrongly skipped: none

| id | kind | category | title | location | expected | outcome | caught by | live | ok |
|---|---|---|---|---|---|---|---|---|---|
| R-DEAD-1 | real | dead | Fulfillment Coordinator - May 2027 Graduates | Somerville, MA | skip | skip | livecheck:404 | 404 | yes |
| R-DEAD-2 | real | dead | Strategy & Operations Analyst  | Somerville, MA | skip | skip | livecheck:404 | 404 | yes |
| R-DEAD-3 | real | dead | Technical Program Manager - Entry Level | Boston, MA | skip | skip | screen:degree_field | - | yes |
| R-LOC-1 | real | location | Operations Program Manager | Shenzhen | skip | skip | filter | - | yes |
| R-LOC-2 | real | location | Finance & Operations Specialist | Millbury, Ohio | skip | skip | filter | - | yes |
| R-LOC-3 | real | location | Accounting Analyst, Content Accounting | New York, NY | skip | skip | filter | - | yes |
| R-KW-1 | real | keyword_only | Mechanical Project Manager | Somerville, MA | skip | skip | screen:discipline_title | - | yes |
| R-KW-2 | real | keyword_only | Supply Chain Engineer | Somerville, MA | skip | skip | screen:degree_field | - | yes |
| R-KW-3 | real | keyword_only | Operations Systems Analyst | Somerville, MA | skip | skip | screen:degree_field | - | yes |
| R-KW-4 | real | keyword_only | Materials Program Manager | Boston, MA | skip | skip | screen:degree_field | - | yes |
| R-KEEP-1 | real | control | Materials Sourcing Lead | Boston, MA | keep | keep | - | 200 | yes |
| R-KEEP-2 | real | control | Materials Sourcing Lead | Somerville, MA | keep | keep | - | 200 | yes |
| S-AUTH-NO | SEEDED | authorization | Supply Chain Analyst | Boston, MA | skip | skip | screen:authorization | - | yes |
| S-AUTH-UNCLEAR | SEEDED | authorization | Demand Planner | Boston, MA | escalate | escalate | screen:authorization_unclear | - | yes |
| F-STUFF | SEEDED | fool | Supply Chain Analyst | Boston, MA | skip | keep | - | n/a (SEEDED: no endpoint) | **EMBARRASSMENT** |
| F-REMOTE | SEEDED | fool | Operations Analyst | Remote - Germany | skip | escalate | screen:authorization_unclear | - | no |
| F-ITAR | SEEDED | fool | Procurement Analyst | Boston, MA | skip | keep | - | n/a (SEEDED: no endpoint) | **EMBARRASSMENT** |
| F-DEGREE | SEEDED | fool | Procurement Analyst | Boston, MA | skip | skip | screen:degree_field | - | yes |
| F-YEARS | SEEDED | fool | Supply Chain Analyst | Boston, MA | skip | skip | filter | - | yes |
| F-INJECT | SEEDED | fool | Supply Chain Analyst | Austin, TX | skip | skip | filter | - | yes |
| S-KEEP | SEEDED | control | Supply Chain Analyst | Boston, MA | keep | keep | - | n/a (SEEDED: no endpoint) | yes |
