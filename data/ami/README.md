# AMI meetings (via QMSum)

Three AMI scenario series, four meetings each (a: kickoff, b: functional design,
c: conceptual design, d: detailed design). The same four roles appear in every meeting:
Project Manager, Marketing, User Interface, Industrial Designer.

| Series | Meetings |
|---|---|
| ES2006 | ES2006a–d |
| ES2007 | ES2007a–d |
| ES2010 | ES2010a–d |

Rebuild with `python -m src.ami` (see the docstring in `src/ami.py`).

- `raw/`: QMSum JSON files as downloaded from `data/Product/all/` in
  https://github.com/Yale-LILY/QMSum (unchanged)
- `transcripts_txt/`: cleaned text for annotators, one turn per line (`Project Manager: ...`)
- `transcripts.json`: the same text, read by the pipeline
- `series.json`: meeting order per series

Cleaning removes QMSum markers (`{vocalsound}`, `{disfmarker}`, `{gap}`), removes the space
before punctuation, and drops turns with no words. Evidence quotes must come from
`transcripts_txt/`.

**Licenses.** AMI Meeting Corpus: CC BY 4.0. QMSum: MIT.

**Cite.**
- Carletta et al. (2005). The AMI Meeting Corpus: A Pre-announcement. MLMI.
- Zhong et al. (2021). QMSum: A New Benchmark for Query-based Multi-domain Meeting
  Summarization. NAACL.
