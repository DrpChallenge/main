# Technical report template (4th DRP Challenge, AAMAS 2027)

All participants submit a short technical report (PDF, at least 2 pages) describing their approach, using this template.
**The report is required to receive a certificate:** certificates are awarded to every participant whose program runs successfully and who has submitted a report.

| File | Purpose |
|---|---|
| `drp_report.tex` | Two-column LaTeX template with three sections (Introduction, Method, Experiments); plain `article`, compiles with pdfLaTeX on Overleaf or TeX Live |
| `drp_refs.bib` | The two pre-loaded references; add your own entries below the marker line |

Quick start: upload both files to a new [Overleaf](https://www.overleaf.com) project, or run

```
pdflatex drp_report && bibtex drp_report && pdflatex drp_report && pdflatex drp_report
```

## Requirements for the report

- At least 2 pages including references, two-column, US letter (the template already does this).
- Keep the two citations in the first sentence of the Introduction (`\cite{ding2026drpchallenge}` and `\cite{ding2023marl4drp}`).
- Report your cost on random instances (`calculate_cost.py --seed N`) and state the seed, so results are reproducible.
- Upload the PDF on the [Participate & Leaderboard](https://www.drp-challenge.com/participate) page, separately from your code (ZIP).

## What happens to the reports

- Each report is a separate paper. Its authors are the participant alone or, for a team, all team members. The organisers are not listed as authors.
- After the competition, we recommend posting your report on [arXiv](https://arxiv.org) or [Zenodo](https://zenodo.org). You keep the right to publish it elsewhere, for example at a workshop or in your institutional repository. The organisers will endorse first-time arXiv submitters in `cs.MA` on request.

See also [How to cite](../README.md#how-to-cite) in the main README.
