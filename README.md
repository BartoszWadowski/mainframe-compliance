# Mainframe Compliance · Batch controls and audit evidence

[Po polsku](README.pl.md) · [Control design](methodology.md) · [Findings and retest](reports/findings.csv)

**CARDCLR returned RC00, but two records were missing.** The job produced 8,448 of 8,450 expected records. The duty lead also approved the restart three minutes after it began. The next shift needs to reconcile the output and investigate the late approval separately.

I built this Python review using fictional z/OS-style extracts. It checks escalation times, restart approvals, scheduled runs and output counts.

## What changed after the evidence review?

| Case | What the reviewer found | Decision at 08:00 UTC |
| --- | --- | --- |
| PAYPOST · restart | Approval at 00:09 preceded the 00:14 restart. The reviewer received the evidence later. | Close the approval finding. |
| PAYPOST · escalation | The incident was logged after 17 minutes against a 15-minute limit. | Keep the escalation finding open. |
| CARDCLR · restart | The retry started at 00:56. Approval followed at 00:59. | Keep the approval finding open. |

[Inspect the evidence and actions for all ten findings](reports/findings.csv)

## Explore the dashboard

On GitHub, choose **Code → Download ZIP**, extract the folder and open `index.html` locally. Select a finding to see the job timeline. **Omówienie PL** includes four guided cases in Polish.

![Night shift dashboard with paired escalation and restart findings and a UTC job timeline](reports/preview.png)

## Handover memo · 18–19 December 2026

The review starts with the schedule. A missing run can then surface as a gap. It covers **30 scheduled jobs, 33 executions and 21 evidence records**. The four controls yield 52 applicable checks per pass. The first review at 06:00 UTC identifies 10 findings across six jobs. Evidence received by 08:00 resolves three, leaving **seven open findings across five jobs**.

| Inspect | Decision to explain |
| --- | --- |
| PAYPOST | Distinguish an escalation 17 minutes after the failure from an approval issued before restart but delivered to the reviewer after handover. |
| CARDCLR | Compare the time of approval with the retry start. Match the accepted output to the expected record count. |
| ACCTSUM | Request scheduler evidence. The absence of a run could reflect an incomplete extract. |
| FXEXPORT | Inspect CTL-859. The output check was performed before handover and the evidence arrived afterwards. |

The severity bands and 15-minute escalation window are local rules for this case. A pass assesses one control on the supplied data. No command is sent to a mainframe.

## Reproduce the review

Use Python 3.10+ and the standard library. Run from this directory.

```bash
python build.py
python -m unittest discover -v
```

[build.py](build.py) runs [review.py](review.py), refreshes [reports](reports) and generates the self-contained dashboard. The source extracts are in [data](data). The [methodology](methodology.md) describes the two cutoffs, test populations, handling of missing records and limits. [Polish control notes](controls.pl.md) include source links. The tests and static preview refer to the supplied scenario.

## Related case

[SAP Access Review](https://github.com/BartoszWadowski/sap-access-review) examines conflicting payment roles and access retained after departure.
