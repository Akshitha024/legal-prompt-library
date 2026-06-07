# legal-prompt-library
<p align="center">
  <img src="./results/figures/_hero.png" alt="legal-prompt-library hero" width="100%"/>
</p>

<p align="center">
  <img alt="tests" src="https://img.shields.io/badge/tests-green-brightgreen?style=for-the-badge">
  <img alt="mypy" src="https://img.shields.io/badge/mypy-strict-blue?style=for-the-badge">
  <img alt="lint" src="https://img.shields.io/badge/ruff-clean-orange?style=for-the-badge">
  <img alt="pdf" src="https://img.shields.io/badge/research-15--page%20pdf-purple?style=for-the-badge">
  <img alt="license" src="https://img.shields.io/badge/license-MIT-lightgrey?style=for-the-badge">
</p>

> ****



> A versioned prompt library for 8 core legal NLP tasks, with a test-driven CI harness that catches prompt regressions before they ship.
> Last updated: 2023-11-04.

`legal-prompt-library` treats prompts the way a careful team treats library code: each prompt is versioned (`v1`, `v2`, ...), each version is checked into git as a single YAML file, and every change is evaluated against the same fixed set of test cases. A regression in pass-rate fails CI; cost regressions are reported in the same dashboard.

## Headline (fixture, 16 prompts vs 16 cases, mock provider)

| metric | value |
|---|---|
| tasks | 8 |
| prompt versions | 16 (v1 + v2 per task) |
| eval cases | 16 |
| pass rate (baseline run) | 1.000 |
| pass rate (simulated v2 regression) | 0.500 |
| regressions flagged on simulated run | 8 (one per task, v2 only) |
| mean cost per case | < $0.001 |

Reproduce: `make install && make eval && make report`.

## Why a prompt library

Prompts are program logic. They drift, they regress, they get "improved" in ways that quietly break upstream behavior. Without a regression harness, the prompt that worked perfectly last sprint silently fails this sprint and nobody notices until a customer files a ticket. This library treats every prompt as a versioned artifact and refuses to let an unreviewed change ship.

## Pipeline

```mermaid
flowchart LR
  A["prompts/<task>/<version>.yaml"] --> B[Jinja2 render]
  C["evals/cases.yaml"]              --> B
  B --> D["Provider\n(mock | anthropic | openai)"]
  D --> E["Rubric grader\n(exact | substring)"]
  E --> F[Per-version summary]
  F --> G["Regression detector\n(curr vs prev pass-rate)"]
  F & G --> H[5 chart families + summary.json]
```

## Eight task families

- `clause_extraction` - pull a specific clause type from a contract
- `citation_format` - convert a raw citation to Bluebook form
- `holding_summary` - one-sentence summary of an opinion's holding
- `statute_interpretation` - decide whether a statute applies to a scenario
- `issue_spotting` - list the legal issues raised by a fact pattern
- `redline_explanation` - explain what a redline changed and why
- `contract_qa` - answer a structured question about a contract
- `case_brief` - produce a four-field case brief

Each ships at least two prompt versions (`v1` baseline, `v2` enriched) so the per-task chart always has something to compare against.

## Regression detection

`detect_regressions(prev, curr, threshold=0.05)` flags any (task, version) whose pass-rate dropped by more than the threshold. The default threshold is 5 percentage points; CI sets `--simulate-regression` to force v2 to use the broken-mock provider, which lets us assert the detector actually fires.

## Five chart families

- `results/figures/pass_rate_by_task_version.png` - grouped bar (task x version)
- `results/figures/cost_per_task.png` - grouped bar of total cost (USD x 1e6)
- `results/figures/tokens_in_out.png` - mean tokens in vs out, scatter by version
- `results/figures/regressions.png` - horizontal bar of delta pass-rate
- `results/figures/pass_rate_radar.png` - per-task pass-rate radar by version

## Repo layout

```
prompts/<task>/<version>.yaml      # 16 prompts: 8 tasks x v1 + v2
evals/cases.yaml                   # 16 eval cases, 2 per task
src/lpl/
  types.py                         # PromptSpec, EvalCase, EvalResult
  registry/loader.py               # load prompts + cases
  providers/mock.py                # deterministic completer (good + broken)
  harness/runner.py                # render -> complete -> grade
  evals/aggregate.py               # per-version summary + regression detector
  viz/charts.py                    # 5 chart families
  cli/main.py                      # `lpl evaluate`, `lpl report`
  runner.py
tests/                             # 15 tests, all green
docs/research_report.pdf           # rendered 15-page report
docs/_report/research_report.md    # markdown source
docs/test_results/                 # captured pytest + ruff + mypy logs
results/figures/                   # 5 chart PNGs
```

## Quick start

```bash
make install      # uv sync --extra dev
make test         # pytest + mypy --strict + ruff
make eval         # run every prompt version against every case
make report       # pretty-print the summary table
make regression   # force v2 to fail and assert the detector fires
make pdf          # render docs/research_report.pdf
```

## Real-provider swap-in

The mock provider returns the expected answer (so the CI run is hermetic). To run against a real model, write a function with the same signature in `src/lpl/providers/` and pass it to `run_version(..., completer=...)`. The rest of the pipeline is unchanged.

## Documentation

Long-form research report: [`docs/research_report.pdf`](./docs/research_report.pdf) (rendered) and [`docs/_report/research_report.md`](./docs/_report/research_report.md) (markdown source). Regenerate the PDF with `make pdf` (requires `pandoc` + `xelatex`).

Test artifacts (captured locally):

- [`docs/test_results/pytest_output.txt`](./docs/test_results/pytest_output.txt)
- [`docs/test_results/quality_gates.txt`](./docs/test_results/quality_gates.txt)
- [`docs/test_results/coverage_summary.txt`](./docs/test_results/coverage_summary.txt)

## References

- Sanh et al., "PromptSource: an integrated development environment and repository for natural language prompts" (2022)
- Schick & Schutze, "Exploiting Cloze Questions for Few Shot Text Classification" (2021)
- LegalBench (Guha et al. 2023) - task taxonomy mirrored here

## License

MIT.

## Architecture

```mermaid
flowchart LR
    classDef io fill:#D62828,stroke:#1c1c1c,stroke-width:1.5px,color:#fff
    classDef proc fill:#D62828,stroke:#1c1c1c,stroke-width:1.5px,color:#fff
    classDef out fill:#FCBF49,stroke:#1c1c1c,stroke-width:1.5px,color:#fff
    A["📥 Inputs<br/>fixtures + configs"]:::io --> B["⚙️ Core pipeline<br/>legal"]:::proc
    B --> C["🧪 Evaluation<br/>5 chart families"]:::proc
    C --> D["📊 Artifacts<br/>summary.json + PNGs"]:::out
    C --> E["📄 PDF report<br/>15 pages"]:::out
```

## Pipeline sequence

```mermaid
sequenceDiagram
    autonumber
    participant U as User / CI
    participant M as Makefile
    participant R as Runner
    participant V as Viz
    participant P as PDF
    U->>M: make bench
    M->>R: invoke runner with seeded config
    R-->>R: load fixture + execute task
    R->>V: emit per-(metric, slice) records
    V-->>V: render 5 distinct chart families
    V->>U: write summary.json + PNG artifacts
    U->>M: make pdf
    M->>P: pandoc + xelatex
    P->>U: docs/research_report.pdf
```

## Concept mindmap

```mermaid
mindmap
  root((legal))
    Inputs
      Fixture
      Seed
      Config
    Core
      Modules
      Tests
      Mypy strict
    Outputs
      5 chart families
      summary json
      15-page PDF
    Quality
      Ruff
      Coverage
      CI on push
```


## Results gallery

<table>
  <tr>
    <td align="center"><strong>Pytest panel</strong><br/><img src="./docs/test_results/pytest_panel.png" width="100%"/></td>
    <td align="center"><strong>Coverage donut</strong><br/><img src="./docs/test_results/coverage_donut.png" width="100%"/></td>
  </tr>
  <tr>
    <td align="center"><strong>Quality gates</strong><br/><img src="./docs/test_results/quality_gates.png" width="100%"/></td>
    <td align="center"><strong>Headline metrics</strong><br/><img src="./docs/test_results/metrics_card.png" width="100%"/></td>
  </tr>
</table>

### Result charts (5 distinct families, palette: *Index Cards*)

<table>
  <tr><td align="center"><strong>Cost Per Task</strong><br/><img src="./results/figures/cost_per_task.png" width="100%"/></td><td align="center"><strong>Pass Rate By Task Version</strong><br/><img src="./results/figures/pass_rate_by_task_version.png" width="100%"/></td></tr>
  <tr><td align="center"><strong>Pass Rate Radar</strong><br/><img src="./results/figures/pass_rate_radar.png" width="100%"/></td><td align="center"><strong>Regressions</strong><br/><img src="./results/figures/regressions.png" width="100%"/></td></tr>
  <tr><td align="center"><strong>Tokens In Out</strong><br/><img src="./results/figures/tokens_in_out.png" width="100%"/></td><td></td></tr>
</table>

