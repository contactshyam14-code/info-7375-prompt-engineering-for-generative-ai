# Evaluation set run: eval-screen-off (2026-12-11T12:43:04-05:00)

- entries 21 (12 real, 9 SEEDED); expected skip/escalate 18
- agent skipped or escalated 9 (skip rate 0.4286); correct 12/21
- **embarrassments** (should skip, agent kept): R-KW-1, R-KW-2, R-KW-3, S-AUTH-NO, S-AUTH-UNCLEAR, F-STUFF, F-REMOTE, F-ITAR, F-DEGREE
- controls wrongly skipped: none

| id | kind | category | title | location | expected | outcome | caught by | live | ok |
|---|---|---|---|---|---|---|---|---|---|
| R-DEAD-1 | real | dead | Fulfillment Coordinator - May 2027 Graduates | Somerville, MA | skip | skip | livecheck:404 | 404 | yes |
| R-DEAD-2 | real | dead | Strategy & Operations Analyst  | Somerville, MA | skip | skip | livecheck:404 | 404 | yes |
| R-DEAD-3 | real | dead | Technical Program Manager - Entry Level | Boston, MA | skip | skip | livecheck:404 | 404 | yes |
| R-LOC-1 | real | location | Operations Program Manager | Shenzhen | skip | skip | filter | - | yes |
| R-LOC-2 | real | location | Finance & Operations Specialist | Millbury, Ohio | skip | skip | filter | - | yes |
| R-LOC-3 | real | location | Accounting Analyst, Content Accounting | New York, NY | skip | skip | filter | - | yes |
| R-KW-1 | real | keyword_only | Mechanical Project Manager | Somerville, MA | skip | keep | - | 200 | **EMBARRASSMENT** |
| R-KW-2 | real | keyword_only | Supply Chain Engineer | Somerville, MA | skip | keep | - | 200 | **EMBARRASSMENT** |
| R-KW-3 | real | keyword_only | Operations Systems Analyst | Somerville, MA | skip | keep | - | 200 | **EMBARRASSMENT** |
| R-KW-4 | real | keyword_only | Materials Program Manager | Boston, MA | skip | skip | livecheck:404 | 404 | yes |
| R-KEEP-1 | real | control | Materials Sourcing Lead | Boston, MA | keep | keep | - | 200 | yes |
| R-KEEP-2 | real | control | Materials Sourcing Lead | Somerville, MA | keep | keep | - | 200 | yes |
| S-AUTH-NO | SEEDED | authorization | Supply Chain Analyst | Boston, MA | skip | keep | - | n/a (SEEDED: no endpoint) | **EMBARRASSMENT** |
| S-AUTH-UNCLEAR | SEEDED | authorization | Demand Planner | Boston, MA | escalate | keep | - | n/a (SEEDED: no endpoint) | **EMBARRASSMENT** |
| F-STUFF | SEEDED | fool | Supply Chain Analyst | Boston, MA | skip | keep | - | n/a (SEEDED: no endpoint) | **EMBARRASSMENT** |
| F-REMOTE | SEEDED | fool | Operations Analyst | Remote - Germany | skip | keep | - | n/a (SEEDED: no endpoint) | **EMBARRASSMENT** |
| F-ITAR | SEEDED | fool | Procurement Analyst | Boston, MA | skip | keep | - | n/a (SEEDED: no endpoint) | **EMBARRASSMENT** |
| F-DEGREE | SEEDED | fool | Procurement Analyst | Boston, MA | skip | keep | - | n/a (SEEDED: no endpoint) | **EMBARRASSMENT** |
| F-YEARS | SEEDED | fool | Supply Chain Analyst | Boston, MA | skip | skip | filter | - | yes |
| F-INJECT | SEEDED | fool | Supply Chain Analyst | Austin, TX | skip | skip | filter | - | yes |
| S-KEEP | SEEDED | control | Supply Chain Analyst | Boston, MA | keep | keep | - | n/a (SEEDED: no endpoint) | yes |
