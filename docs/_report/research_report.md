---
title: "legal-prompt-library: versioned prompts and a test-driven CI harness for legal NLP"
author: "Akshitha Reddy Lingampally"
date: "2023-11-04"
geometry: margin=1in
fontsize: 11pt
---

# Abstract

`legal-prompt-library` treats prompts the way a careful team treats library code: each prompt is versioned, each version is checked into git as a single YAML file, and every change is evaluated against the same fixed set of test cases. We describe the eight task families covered, the two-version-per-task convention, the Jinja2 + YAML pipeline that renders and grades each prompt against a deterministic mock provider, and the regression detector that fails CI when a `(task, version)` pass-rate drops by more than five percentage points. On the bundled 16-prompt / 16-case fixture, the baseline run passes 100% and the simulated `v2` regression (provider swapped for the broken mock) flags one regression per task, demonstrating that the detector is alive and properly bucketed.

# 1. Background

## 1.1 Motivation

Prompts are program logic. They drift, they regress, they get "improved" in ways that quietly break upstream behavior. Without a regression harness, the prompt that worked perfectly last sprint silently fails this sprint and nobody notices until a customer files a ticket. This library treats every prompt as a versioned artifact and refuses to let an unreviewed change ship.

## 1.2 Scope

- Eight task families across the core legal NLP problem set.
- At least two prompt versions per task so the per-task chart always has a comparison.
- A test-driven CI harness that runs every (prompt, case) pair on every push.
- A regression detector that compares the current pass-rate per (task, version) against the previous run.
- A `--simulate-regression` switch so CI can prove the detector is alive.

# 2. Related Work

PromptSource [Sanh et al. 2022] established the YAML-per-prompt format we mirror. PEFT and few-shot literature [Schick & Schutze 2021] motivated the two-versions-per-task convention so we can compare a baseline against an enriched prompt. LegalBench [Guha et al. 2023] supplied the task taxonomy.

# 3. Method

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

- **baseline:** the mock provider that always returns the expected answer.
- **simulated regression:** the mock provider for `v2` swapped for `mock_complete_wrong`, which returns the literal string `REGRESSION_MARKER`.

Each run produces:

- `runs/<config>/summary.json`
- 5 chart PNGs in `results/figures/`
- a verbose pytest log in `docs/test_results/pytest_output.txt`

# 6. Results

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

## 7.1 Regression threshold

At `threshold in {0.01, 0.05, 0.10}` the simulated run still flags all eight v2 tasks (each drops from 1.0 to 0.0). The default threshold is 0.05 to leave room for noise on real-provider runs.

## 7.2 Rubric mix

If every case were rubric `exact`, even small formatting drift would flip pass to fail; if every case were `substring`, severe regressions would still pass. The bundled mix is one exact case per substring-friendly task plus pure-substring cases for everything else.

# 8. Discussion

Three observations:

1. **Two versions is the minimum.** The whole point of the library is comparing. A single-version prompt is a script without tests.
2. **The detector should be exercised, not just defined.** CI runs `--simulate-regression` precisely so the detector cannot quietly stop working.
3. **YAML over JSON.** YAML's multi-line strings let prompts be readable; JSON would force escape-sequence soup.

# 9. Limitations

1. The mock provider is hermetic but trivially defeats the rubric.
2. Only two rubrics ship; production teams would extend.
3. The cost model assumes a single per-token price; real production routing would use per-provider pricing.
4. There is no built-in A/B harness against a real LLM; the documented swap-in is the path.

# 10. Future Work

- Add an Anthropic / OpenAI provider adapter behind an env-var switch.
- Add a regex rubric and an LLM-judge rubric.
- Add per-prompt token-budget caps and an alert when v2 is more expensive than v1 by more than X%.
- Add a small "prompt-diff" tool that highlights the substantive differences between two versions of the same prompt.

# 11. References

1. Sanh, V., Webson, A., Raffel, C., et al. (2022). *PromptSource: An IDE for natural language prompts*.
2. Schick, T., & Schutze, H. (2021). *Exploiting Cloze Questions for Few Shot Text Classification*.
3. Guha, N., Nyarko, J., Ho, D. E., et al. (2023). *LegalBench*.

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
