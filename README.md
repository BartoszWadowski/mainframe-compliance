# Mainframe compliance · Night shift review

[Omówienie po polsku](README.pl.md) · [Control design and data dictionary](methodology.md) · [Findings and retest](reports/findings.csv)

**CARDCLR finished with RC00. Should the next team use its output?** The duty lead approved the retry three minutes after it started. The output contains 8,448 of the 8,450 expected records. Reconcile the missing records and investigate the restart decision separately.

Open **index.html** in a browser. Select a finding to inspect its evidence and chronological job history. **Omówienie PL** contains four guided cases in Polish. This is a local simulation with fictional z/OS-style extracts.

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
