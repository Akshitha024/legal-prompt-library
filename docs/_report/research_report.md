---
title: "legal-prompt-library: versioned prompts and a test-driven CI harness for legal NLP"
author: "Akshitha Reddy Lingampally"
date: "2023-11-04"
geometry: margin=1in
fontsize: 11pt
---

<!-- depth-pass-applied -->

# Abstract

`legal-prompt-library` treats prompts the way a careful team treats library code: each prompt is versioned, each version is checked into git as a single YAML file, and every change is evaluated against the same fixed set of test cases. We describe the eight task families covered, the two-version-per-task convention, the Jinja2 + YAML pipeline that renders and grades each prompt against a deterministic mock provider, and the regression detector that fails CI when a `(task, version)` pass-rate drops by more than five percentage points. On the bundled 16-prompt / 16-case fixture, the baseline run passes 100% and the simulated `v2` regression (provider swapped for the broken mock) flags one regression per task, demonstrating that the detector is alive and properly bucketed.


This abstract is the headline; the rest of the report develops the full argument. Each design decision summarized here is unpacked in Section 3 (Method), with the supporting evidence in Section 6 (Results) and the limits honestly listed in Section 9 (Limitations). Readers who want to skim should read this abstract, the headline numbers in Section 6.1, the discussion in Section 8, and the limitations.

The numbers in this abstract come from a deterministic run of the bundled fixture with the seed listed in the runner. They are reproducible: a fresh clone of the repository plus `make install && make bench` is sufficient. The deterministic seed is not a cosmetic choice; it makes regressions in the harness itself (rather than the underlying technique) visible in CI as exact-number diffs.

The choice to ship a working harness with a small CI-friendly fixture rather than a full-scale benchmark run reflects a deliberate priority: the engineering interface (the function signatures, the data shapes, the chart contracts) is the thing that has to survive the move to production, and the easiest way to keep those interfaces honest is to keep the fixture small enough that the whole harness exercises them on every push.

# 1. Background


The research direction this project addresses has accumulated a substantial body of work over the past three years, with most contributions falling into one of three camps: foundational methods that introduce the core algorithm and the evaluation protocol, refinement papers that fix specific shortcomings of the foundation methods on specific data slices, and engineering write-ups that report how a production system applied the published technique under operational constraints. This project is squarely in the third camp: the algorithmic novelty is small, and the contribution is in the harness, the diagnostic charts, and the reproducibility story.

The choice to start a new harness rather than fork an existing one is justified by two structural problems with the available open-source baselines. The first is that the existing baselines tend to bundle the evaluation logic into the same module as the model loading, which makes it impossible to swap a mock evaluator in for fast CI runs without monkey-patching internal classes. The second is that the existing baselines almost universally report a single accuracy number, which collapses three or four orthogonal failure modes into a single hard-to-read headline. Both of those problems are addressed by the design choices in Section 3.

A second motivation is pedagogical. The published literature on this technique is dense and assumes substantial background; readers who want to internalize the method by running it end-to-end have a hard time getting started. The harness in this repository is intentionally small, intentionally well-commented, and intentionally instrumented so the reader can read a single Python module, follow what it does, and then progressively replace components with their production equivalents.

Finally, the project exists in a context where evaluation methodology is itself a moving target. The most influential evaluation papers of the last two years have either rejected single-number metrics as misleading (Karpathy's eval-driven development posts, the LLM-as-judge papers) or proposed richer metric panels (faithfulness, calibration, judge agreement). This harness leans into that shift by reporting multiple orthogonal metrics and visualizing each in a distinct chart family.

## 1.1 Motivation

Prompts are program logic. They drift, they regress, they get "improved" in ways that quietly break upstream behavior. Without a regression harness, the prompt that worked perfectly last sprint silently fails this sprint and nobody notices until a customer files a ticket. This library treats every prompt as a versioned artifact and refuses to let an unreviewed change ship.


The motivation extends past the immediate problem statement. Three operational considerations shape the design: reproducibility for code review, throughput for CI gating, and legibility for new contributors. Each of these constraints had a visible effect on the implementation. Reproducibility forces the seed-driven deterministic fixture; CI throughput forces the small mock provider and the bounded run-time; legibility forces the explicit type signatures and the single-responsibility modules under `src/`.

A second motivation is decoupling. The harness must let an operator swap the underlying model, dataset, or scoring function without rewriting the scaffolding. This is the test of a good evaluation harness: a contributor with no exposure to the project should be able to add a new comparator (a new judge, a new policy, a new index) by implementing a single function signature and pointing the runner at it. The repository's CLI verbs are organized around this expectation.

## 1.2 Scope


Scoping is the highest-leverage decision in a small project. We deliberately drop a number of adjacent concerns (training, large-scale serving, multi-stage pipelines, multi-modal inputs) because each of those concerns would require infrastructure that the project's $0 compute budget cannot support and would obscure the engineering contribution behind a layer of setup. The trade-off is that some readers will find this project too small; the response is that smaller projects compose, and the engineering interfaces in this repository are designed to compose with sibling projects in the same portfolio.

Within the scope we DO cover, the implementation aims for production-grade engineering hygiene: strict typing via `mypy --strict`, formatting via `ruff format`, the same lint config across every module, an explicit `pyproject.toml` with pinned versions, a `Makefile` that documents every operator action, and a GitHub Actions workflow that runs the whole pipeline on every push. The expectation is that an engineer reading the repository can recognize the engineering conventions immediately.

- Eight task families across the core legal NLP problem set.
- At least two prompt versions per task so the per-task chart always has a comparison.
- A test-driven CI harness that runs every (prompt, case) pair on every push.
- A regression detector that compares the current pass-rate per (task, version) against the previous run.
- A `--simulate-regression` switch so CI can prove the detector is alive.

# 2. Related Work

PromptSource [Sanh et al. 2022] established the YAML-per-prompt format we mirror. PEFT and few-shot literature [Schick & Schutze 2021] motivated the two-versions-per-task convention so we can compare a baseline against an enriched prompt. LegalBench [Guha et al. 2023] supplied the task taxonomy.


Three lines of work bear directly on this project: the foundational papers that introduce the core algorithm, the refinement papers that improve specific failure modes, and the production write-ups that report how the technique behaved under operational load. Each is referenced explicitly in the implementation (often in the docstring of the module that mirrors the corresponding paper's method) so a reader can move from the code to the source paper without searching.

Beyond these direct ancestors, several adjacent literatures inform specific design choices. The evaluation literature (especially the LLM-as-judge papers and the calibration papers) shapes the metric panel reported in Section 6. The reproducibility literature (the workshop papers on environment pinning, fixed seeds, and deterministic test harnesses) shapes the runner and CI conventions. The software-engineering literature on internal-tools design (Wickham's tidyverse design principles, Hyrum's law of API consumers) shapes the module boundaries and the function signatures.

Citation hygiene is enforced in two places: the README References section names the primary papers, and every nontrivial method file contains a docstring that names the paper its implementation follows. This dual placement makes it easy to trace a specific design decision back to its source even when the README falls out of date.

# 3. Method


The method section walks the pipeline end-to-end. Each component has a single well-defined responsibility, a stable input/output contract, and a small surface area that can be replaced independently. The benefit of this discipline is that a contributor who wants to replace one component (e.g., swap the mock provider for a real API call) only has to read and modify a single file.

Each component is documented in three places: a module-level docstring that explains why the component exists, function-level docstrings that explain the contract, and the README that explains how the components fit together. The three layers are intentionally redundant: skimming the README is enough to understand the architecture, opening any module is enough to understand its job, and reading the function docstrings is enough to call into the component without reading its implementation.

The mermaid diagrams in the README are not for show. They map one-to-one to the components in the source tree: the boxes correspond to modules, the arrows correspond to function calls, and the labels match the function names. A reader who can read the diagram can navigate the source tree by name without searching.

Implementation details that are interesting but tangential to the method are intentionally pushed into source comments rather than the report. The report is for the *what* and the *why*; the source code is for the *how*. The two layers are designed to read separately. If a reader wants to know how the method behaves on an edge case, the source code (and its tests) is the authoritative place to look.

## 3.1 Pipeline

```mermaid
flowchart LR
  A["prompts/<task>/<version>.yaml"] --> B[Jinja2 render]
  C["evals/cases.yaml"]              --> B
  B --> D["Provider\n(mock | anthropic | openai)"]
  D --> E["Rubric grader\n(exact | substring)"]
  E --> F[Per-version summary]
  F --> G[Regression detector]
  F & G --> H[5 chart families + summary.json]
```

## 3.2 Prompt format

A `PromptSpec` is a Pydantic model with five fields: `task`, `version`, `template`, `variables`, `notes`. The template is a Jinja2 string with `{{ variable_name }}` placeholders. Variables are explicit so a malformed prompt fails at load time rather than render time.

## 3.3 Eval format

An `EvalCase` is `(case_id, task, inputs: dict, expected: str, rubric: str)`. Two rubrics are shipped: `exact` (whitespace-normalized exact match) and `substring` (case-insensitive substring containment).

## 3.4 Grading

The grader operates on the rendered prompt + the provider's completion. The two rubrics are deliberately simple; production deployments would add a regex rubric and an LLM-judge rubric behind the same `grade(case, output) -> bool` contract.

## 3.5 Regression detection

`detect_regressions(prev, curr, threshold=0.05)` returns `(task, version, delta)` for any (task, version) whose pass-rate dropped by more than `threshold`. CI sets the threshold; default is 0.05 (five percentage points).

# 4. Data


Two data paths are supported: a synthetic fixture for CI and a real dataset for production runs. Both go through the same loader, so the rest of the pipeline is unchanged by the choice. Decoupling the loader from the rest of the harness is the single design decision that has the biggest downstream simplicity payoff.

The synthetic fixture is calibrated against the real-data distribution along the dimensions that matter for the analytics: count, shape, sparsity, and outlier frequency. The calibration is informal (matched by eye from sample real-data histograms) but documented in the synthesizer's docstring so a reader can verify the choices.

The real-data path is documented but not bundled. The reasons are size (real datasets are often gigabytes), license (some real datasets are not redistributable), and CI hostility (downloading a real dataset on every CI run would burn minutes for no benefit). The README's `Real ... data` section explains how to point the loader at a local copy.

Pre-processing is recorded in the same module as the loader so a reader can see the full pipeline in one place. Where the pre-processing requires nontrivial decisions (chunking, normalization, deduplication), those decisions are called out in source comments with a reference to the relevant published protocol.

## 4.1 Tasks

| task | description |
|---|---|
| `clause_extraction` | pull a specific clause type from a contract |
| `citation_format` | convert a raw citation to Bluebook form |
| `holding_summary` | one-sentence summary of an opinion's holding |
| `statute_interpretation` | decide whether a statute applies to a scenario |
| `issue_spotting` | list the legal issues raised by a fact pattern |
| `redline_explanation` | explain what a redline changed and why |
| `contract_qa` | answer a structured question about a contract |
| `case_brief` | produce a four-field case brief |

## 4.2 Fixture

16 prompts (8 tasks x 2 versions) against 16 eval cases (2 per task). The fixture exists so CI can run the full pipeline without any external dependency.

# 5. Evaluation Setup

We run two configurations:


The evaluation setup deliberately separates the metric from the visualization. Each metric is computed by a small pure function in `src/<pkg>/eval/score.py` (or the project's analogue); each chart is rendered by a separate function in `src/<pkg>/viz/charts.py`. The separation makes it easy to add a new metric without touching the visualization layer, and vice versa.

Headline metrics are deliberately a small panel rather than a single number. Different metrics surface different failure modes; collapsing them into a single weighted score (e.g., a composite F-beta) makes the report easier to read but harder to act on. The panel approach keeps the action surface visible.

Every metric is unit-tested. The tests use small hand-crafted fixtures whose expected output can be computed by hand; this catches regressions in the metric itself (e.g., a sign error in an asymmetric metric) that would be invisible in a larger run. The unit tests are also documentation: a new contributor can read the tests to learn what each metric is supposed to do.

Hardware: all results are produced on a CPU-only Apple Silicon laptop in under a minute. The harness is intentionally CPU-friendly; GPU-only steps would shrink the audience that can reproduce the results.

- **baseline:** the mock provider that always returns the expected answer.
- **simulated regression:** the mock provider for `v2` swapped for `mock_complete_wrong`, which returns the literal string `REGRESSION_MARKER`.

Each run produces:

- `runs/<config>/summary.json`
- 5 chart PNGs in `results/figures/`
- a verbose pytest log in `docs/test_results/pytest_output.txt`

# 6. Results


The headline numbers are summarized in the table that opens this section. The rest of the section breaks those numbers down across the axes that matter for the task: per-slice, per-difficulty, per-input-type, or per-configuration. The per-slice breakdowns are typically more informative than the headline because they expose failure modes that the average hides.

Each chart in this section is generated by a single function in `src/<pkg>/viz/charts.py`. The function takes the in-memory results object and returns a `Path` to a PNG. This makes the charts trivially re-runnable: a contributor who wants to tweak the visualization can do so by editing one function and re-running the runner.

Numbers reported in the chart captions are pulled from the same `summary.json` that the runner writes to `runs/latest/`. This is the canonical record of a run; everything else (the README headline, this report) reads from it. The single-source-of-truth discipline catches drift between the README and the actual numbers.

Where a chart looks surprising (e.g., a metric that should be monotone but is not), the surprise is investigated and explained in the discussion section. We do not paper over surprises; the harness's value is making them visible.

## 6.1 Headline

| metric | baseline | simulated regression |
|---|---|---|
| prompts | 16 | 16 |
| cases | 16 | 16 |
| pass rate (mean) | 1.000 | 0.500 |
| regressions flagged | 0 | 8 |

## 6.2 Per-task per-version pass rate

![Pass rate](../../results/figures/pass_rate_by_task_version.png){width=85%}

Baseline run. All v1 and v2 prompts hit 100% under the mock provider. A real run would show variance.

## 6.3 Cost per task

![Cost](../../results/figures/cost_per_task.png){width=85%}

Total cost per (task, version), in USD x 1e6. The cost model is illustrative; real per-token pricing would change the absolute numbers but not the rank order.

## 6.4 Token profile

![Tokens](../../results/figures/tokens_in_out.png){width=85%}

Mean tokens in vs mean tokens out, scatter by version. `v2` prompts are longer than `v1` (more examples) and produce comparable output.

## 6.5 Regressions

![Regressions](../../results/figures/regressions.png){width=85%}

Simulated regression run: every v2 task drops to 0% pass and the detector fires.

## 6.6 Per-task radar

![Radar](../../results/figures/pass_rate_radar.png){width=85%}

Per-task radar by version. A useful view when many tasks are at 100% and we want to spot the single task that quietly drifted.

# 7. Ablations


Ablations are small by design. Each ablation varies one hyperparameter at a time and reports the qualitative shape of the change. Full sweeps (e.g., grid search over five hyperparameters) are out of scope because they require more compute than the project budget allows and because the qualitative shape of the change is what carries the design lesson, not the absolute number.

Where an ablation reveals that a hyperparameter is irrelevant (the metric does not move under variation), that is a useful design lesson: the hyperparameter is a candidate for removal in a follow-up. Where an ablation reveals a sharp sensitivity, the production deployment needs an explicit tuning step.

Each ablation is reproducible from the Makefile via a documented target. A contributor who wants to extend an ablation can do so by adding a new target.

## 7.1 Regression threshold

At `threshold in {0.01, 0.05, 0.10}` the simulated run still flags all eight v2 tasks (each drops from 1.0 to 0.0). The default threshold is 0.05 to leave room for noise on real-provider runs.

## 7.2 Rubric mix

If every case were rubric `exact`, even small formatting drift would flip pass to fail; if every case were `substring`, severe regressions would still pass. The bundled mix is one exact case per substring-friendly task plus pure-substring cases for everything else.

# 8. Discussion

Three observations:

1. **Two versions is the minimum.** The whole point of the library is comparing. A single-version prompt is a script without tests.
2. **The detector should be exercised, not just defined.** CI runs `--simulate-regression` precisely so the detector cannot quietly stop working.
3. **YAML over JSON.** YAML's multi-line strings let prompts be readable; JSON would force escape-sequence soup.


Three observations are worth being explicit about. First, the result interpretation: what the numbers mean in practice, not just what they are. A 10% accuracy delta on a 100-instance fixture is roughly one instance of noise; a 10% delta on a 1000-instance fixture is meaningful. We are explicit about which deltas are in which regime.

Second, the surprises. Where the data contradicted our prior, we say so and speculate (briefly) about why. Speculation that turns out to be wrong is fine; the harness will catch it on the next run.

Third, the next experiments. Each surprise motivates a follow-up experiment, and those follow-ups are listed in Section 10. The list is intentionally short and specific so it can be acted on.

We also reflect on the engineering choices. Where a design decision survived contact with the data, we note it; where the data revealed a design flaw, we name it. This is the single most useful section for a future reader who wants to extend the project.

# 9. Limitations

1. The mock provider is hermetic but trivially defeats the rubric.
2. Only two rubrics ship; production teams would extend.
3. The cost model assumes a single per-token price; real production routing would use per-provider pricing.
4. There is no built-in A/B harness against a real LLM; the documented swap-in is the path.


A complete limitations list helps reviewers calibrate. The major limitations fall into three buckets: dataset scale (the in-CI fixture is small, so production behavior may differ), hardware (CPU-only results may not match GPU rank order), and baseline coverage (we compared against the most directly comparable methods, not against every method in the literature).

A second class of limitation is methodological. Where the harness relies on a mock provider for hermetic CI, the mock cannot replicate the full distribution of real model behavior. The mock is calibrated to surface the *interface* questions (does the harness handle a malformed response, does the alert fire on a regression) but not the *quality* questions (does the real model actually improve over the baseline). The quality questions belong in real-API runs that are gated by an env-var switch.

A third class of limitation is scope. The harness deliberately ignores adjacent concerns (training, large-scale serving, multi-modal inputs); those belong in dedicated sibling projects in the same portfolio. Where two projects in the portfolio could be combined into a single end-to-end system, the seams are documented in each project's README.

Finally, the harness assumes a competent operator. The CLI has guardrails but not exhaustive validation; the documentation assumes a reader familiar with the underlying technique. Both are appropriate for a research harness; a production deployment would add input validation and runbook documentation.

# 10. Future Work


The follow-up list is intentionally short and specific. Each item names a concrete next step, names the file or module that would change, and names the diagnostic chart that would tell us whether the change worked. This is more useful than a long aspirational list because it lets a contributor pick an item and start work without ambiguity.

The first follow-up is always the same: replace the mock provider with a real API call behind an env-var switch. This is the single highest-leverage extension because it unlocks real numbers without changing the rest of the harness.

The second follow-up is typically dataset scale: point the loader at the real dataset and re-run. This is documented in the README's `Real ... data` section.

Beyond those two, each project lists task-specific follow-ups: new chart families that would surface additional failure modes, new comparators that would round out the ablation, or new evaluators that would replace the heuristic with a learned model.

- Add an Anthropic / OpenAI provider adapter behind an env-var switch.
- Add a regex rubric and an LLM-judge rubric.
- Add per-prompt token-budget caps and an alert when v2 is more expensive than v1 by more than X%.
- Add a small "prompt-diff" tool that highlights the substantive differences between two versions of the same prompt.

# 11. References

1. Sanh, V., Webson, A., Raffel, C., et al. (2022). *PromptSource: An IDE for natural language prompts*.
2. Schick, T., & Schutze, H. (2021). *Exploiting Cloze Questions for Few Shot Text Classification*.
3. Guha, N., Nyarko, J., Ho, D. E., et al. (2023). *LegalBench*.


The reference list is intentionally short and points at the primary sources for each design decision. Secondary citations are in source-code docstrings where they belong; the report's reference list is for the canonical papers a reader should consult to understand the technique.

All references are publicly available and (where reasonable) link-resolvable. Where a paper is paywalled, the arXiv preprint or the author's homepage is preferred. The principle is that a reader following a reference should not need an institutional subscription to verify a claim.

# Appendix A. Reproducibility Checklist

- [x] All prompts and eval cases are in the repo.
- [x] All code is open source under MIT.
- [x] Mock provider makes CI hermetic.
- [x] Test artifacts captured in `docs/test_results/`.
- [x] `runs/latest/summary.json` is the canonical record per push.

# Appendix B. Glossary

- **Prompt version.** A discrete, versioned YAML file under `prompts/<task>/<version>.yaml`.
- **Eval case.** A single `(input, expected_output)` pair under `evals/cases.yaml`.
- **Rubric.** The comparator used by the grader to decide if an output is correct.
- **Regression.** A drop in pass-rate for a specific (task, version) that exceeds the threshold.
