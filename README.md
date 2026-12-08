# Trace Budget

A visual companion to Richard Johnson and Lurene Grenier’s *Harder, Better, Faster, Stronger: Semi-Auto Vulnerability Research* (Black Hat USA 2010). The source ranks input traces by nodes reached inside a chosen graph. This independent study asks how that individual ranking behaves when selecting a collection of inputs under an explicit budget.

The application compares a static individual ranking, a cost-normalized ranking, marginal new coverage per cost, and an exact bounded reference. Inspect the coverage graph, replay selected inputs, examine every marginal candidate score, change budgets and target scopes, filter all 432 saved cases and export complete family evidence or filtered CSV.

All inputs are authored abstract graph walks. No source tool, vulnerable binary or production fuzzing target is executed. Coverage counts do not establish bug yield, root cause or exploitability. The static budget wrapper and comparison policies are explicitly authored additions, not attributed to the source authors.

## Reproduce

Python 3.12+ standard library; no package, model, binary or API installation required.

```sh
python3 code/run_study.py
python3 code/check_study.py
python3 build.py
python3 -m http.server --directory website
```

The runner verifies the sealed input and protocol hashes before scoring. Exact results are in `results/study.json`, with all 27,648 subset receipts and complete policy histories. `study/protocol.json` specifies the prospective design. `analysis/protocol-seal.json` records the pre-scoring seal; `analysis/replay.json` records two byte-identical executions. The checker writes a report whose elapsed-time field changes on rerun.

The browser loads a 108,292-byte index, then verifies and loads one 41–97 KB graph-family file at a time. It displays saved results and partial-selection overlays; it does not execute a fuzzer or program-analysis tool.

See [FINDINGS.md](FINDINGS.md), [SOURCES.md](SOURCES.md), [QUALITY.md](QUALITY.md) and [NOTICE.md](NOTICE.md) for interpretation, attribution and verification limits. No affiliation, endorsement or MS research opening is implied.
