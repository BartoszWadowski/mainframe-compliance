# Night shift control workpaper

**Question.** Which exceptions should the incoming shift investigate even after the batch dashboard shows a successful retry?

This exercise uses fictional, simplified extracts from a mainframe scheduler, incident log and control register. The thresholds, severity bands, evidence types and approval roles are local assumptions for a single simulated shift. They carry no regulatory or vendor authority.

## Review window

All timestamps use UTC at one-minute precision. The schedule covers 18 December 2026 at 22:00 through 19 December at 06:00. The review runs twice against the same scheduler history. The first pass includes records received by 06:00. The second includes evidence received by 08:00. The time a control was performed determines whether it was timely. The time a record was received determines when a reviewer could see it.

A finding at handover means either an observed deviation or a gap in the proof available to the incoming team. **Closed** means the second pass obtained sufficient evidence of timely performance. **Open** means the gap or historical deviation still requires follow-up. A later successful run cannot retroactively make an escalation timely. The case timeline is retrospective and includes original event times and post-handover receipts. Use the original evidence field for what was known at handover.

## Data dictionary and validation

The three files use UTF-8, comma separators, headers, and timestamps in `YYYY-MM-DDTHH:MMZ` format. Each job has one scheduled occurrence. Each execution has a distinct extract ID.

| Source | Grain and key | Fields |
| --- | --- | --- |
| [schedule.csv](data/schedule.csv) | One scheduled occurrence per `job` | `stream` groups jobs. `cutoff` is the latest accepted completion. `accepted` lists allowed results separated by a vertical bar. `expected_rows` represents an independent input manifest, with blank meaning out of scope and zero meaning zero rows expected. |
| [runs.csv](data/runs.csv) | One attempt per `run_id` | `job` links to the schedule. `started` and `ended` bound the attempt. `result` is a simplified two-digit return code or abnormal termination (`ABEND`). `operator` identifies the submitter or automatic scheduler. |
| [evidence.csv](data/evidence.csv) | One `reference` per pair of `run_id` and `kind` | `ESC` links to a failed attempt, `AUTH` to a retry, `TOTAL` to an accepted output. `occurred` records performance, `received` availability to the reviewer, and `actor` the person or role performing the action. Only a `TOTAL` record has `rows`. |

The schedule drives the population. Starting from the run log would discard ACCTSUM, which has no execution record. The program rejects duplicate identifiers, orphan links, contradictory timestamps, overlapping attempts for the same job, malformed counts and reruns following an accepted result. An absent record can produce a finding. An invalid extract stops the analysis. Previously generated files then reflect the prior successful run.

## Control matrix

| ID | Population and procedure | Handover findings | Still open | Accountable owner |
| --- | --- | ---: | ---: | --- |
| MF01 | For each of 5 unacceptable attempts, check that escalation occurred no later than 15 minutes after the attempt ended. | 3 | 2 | Shift lead |
| MF02 | For each of 4 retries, verify approval by LEAD1 or LEAD2, independent of the submitter. The approval must be at or after the previous failure and strictly before resubmission. | 2 | 1 | Duty manager |
| MF03 | For all 30 scheduled jobs, verify accepted completion on or before the job-specific cutoff. | 3 | 3 | Batch service owner |
| MF04 | For 13 accepted jobs with a manifest, compare the output total recorded by handover with the expected row count. | 2 | 1 | Data control lead |

MF01–03 carry high priority for operational follow-up in this exercise. MF04 carries medium priority with an explicit instruction to reconcile before downstream release. These categories provide a triage order only. A financial loss estimate would require separate evidence. A failed or missing job has no accepted output, so its completion issue is tracked under MF03 and no new MF04 finding is raised for that absence.

The 52 tests use four different populations. The 10 findings relate to six jobs. Three evidence gaps close at retest, leaving seven findings across five jobs. Only FXEXPORT clears all its findings. Counting findings as distinct outages would overstate the impact.

## Decisions for the incoming team

| Job | Decision and basis |
| --- | --- |
| PAYPOST | Keep the escalation issue open. J04010 ended at 23:56. INC-850 at 00:13 was two minutes late. Close only the approval gap. APR-851 records approval at 00:09 before the 00:14 retry, although it arrived at 06:40. |
| CARDCLR | Hold the output for reconciliation. CTL-855 shows 8,448 rows versus 8,450 expected. The duty lead approved the retry three minutes after it started. A final RC00 does not resolve either question. |
| GLMERGE | Confirm downstream impact. The 01:52 finish missed the 01:45 deadline. INC-856, received at 06:28, verifies escalation nine minutes after failure. |
| RISKETL | Obtain incident ownership and recovery status. A 03:18 ABEND has no matching escalation or accepted completion by the 04:15 cutoff. |
| ACCTSUM | Request scheduler evidence before deciding whether execution was missed or the extract is incomplete. |
| FXEXPORT | Close the evidence gap. CTL-859 received at 06:50 confirms all 920 rows were checked at 04:52. |

## Boundaries and limitations

- AUDRPT permits RC04. CARDCLR requires RC00, so its RC04 requires escalation. VATPOST demonstrates both inclusive boundaries, with escalation at exactly 15 minutes and successful completion exactly at cutoff.
- The model assumes an authoritative schedule and one immutable record per evidence type and attempt. Independent checks of extract completeness, source integrity, delegated authority and record corrections fall outside this exercise.
- The sample contains only ended attempts, and all escalation deadlines fall before handover. For an incident near shift end, a missing escalation at 06:00 may still be within its allowed window. Treat such a handover flag as awaiting evidence until the deadline.
- No dataset contents, payment amounts, dependency graphs, step-level codes or operator commands are available. Row-count agreement alone cannot establish that the correct records were processed. This demonstration cannot restart jobs, release files or change a host.
