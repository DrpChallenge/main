# Technical report template (4th DRP Challenge, AAMAS 2027)

Finalists submit a short technical report (2–4 pages) describing their approach, using this template.
All other participants are warmly encouraged to do the same.

| File | Purpose |
|---|---|
| `drp_report.tex` | Two-column LaTeX template (plain `article`, compiles with pdfLaTeX on Overleaf or TeX Live) |
| `drp_refs.bib` | Pre-loaded references for the DRP environment; add your own entries below the marker line |

Quick start: upload both files to a new [Overleaf](https://www.overleaf.com) project, or run

```
pdflatex drp_report && bibtex drp_report && pdflatex drp_report && pdflatex drp_report
```

## Requirements for the report

- 2 to 4 pages including references, two-column, US letter (the template already does this).
- Keep the citations to the competition paper and the two environment papers in the first sentence of the Introduction (`\cite{ding2026drpchallenge}`, `\cite{ding2022combining,ding2023marl4drp}`). Reports that remove it cannot be included in the compiled competition report.
- Report your cost on random instances (`calculate_cost.py --seed N`) and state the seed, so results are reproducible.
- Submit the PDF together with your final `policy.py` through the submission site.

## What happens to the reports

- Finalists' reports are collected in a single competition report, *The 4th DRP Challenge at AAMAS 2027: Results and Participant Methods*, posted on arXiv by the organisers. Every author of an included report is listed as a co-author of that document.
- You keep the right to publish your report yourself (arXiv, Zenodo, a workshop, your institutional repository). The organisers will endorse first-time arXiv submitters in `cs.MA` on request.
- By submitting a report you agree to its inclusion in the compiled competition report under the CC BY 4.0 licence.

See also [How to cite](../README.md#how-to-cite) in the main README.
