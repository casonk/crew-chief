# Task Benchmarks

Speed benchmarks (`scripts/benchmark.py`, `scripts/llamacpp_bench.sh`) say how
fast a model generates. Test-based benchmarks say whether it can fix code.
Most local-model work in the portfolio is a third kind: a **bounded decision**
— route a message, pick a category, flag urgency, rate risk, fill a field from
a fixed set. `crew-chief taskbench` scores models on those decisions.

## Task format

Tasks use the question types of TypeSafe AI's Jev decision model, so a task
file can run unchanged against local models and against Jev:

| Type | Answer | `criteria` |
|---|---|---|
| `choice` | one option name | map of option name → description |
| `score` | one level, 0..n-1 | ordered list, low → high (2–10 levels) |
| `noul` | yes/no (probability of yes) | optional `{"true": ..., "false": ...}` |

A task file (`benchmarks/decisions/*.json`) holds `questions`, `items` (each a
`state` and the `expected` answers), and an optional keyword `baseline`. Task
data is synthetic: never put real messages, receipts, or personal data in a
task file.

```bash
crew-chief taskbench benchmarks/decisions/message-routing.json \
  --runner rules --runner ollama:qwen3:14b --runner llamacpp:qwen3:32b
```

## Train and test splits, with the train set in every prompt

Every suite has a **train** split and a **test** split (`"split": "train"` or `"test"` on an item; an item with
no `split` is train). The protocol is fixed:

- **The whole train set is always given to the model a priori**, as worked examples in its system prompt
  (`INPUT: ... ANSWER: ...`), whichever runner it is. A model is never asked a question cold unless you
  ask for the ablation below.
- **Results are scored on the test split by default**, and no test item appears in any prompt. A state that
  appears twice in a task file is rejected, so a train answer cannot leak into the test score.
- **Scoring train items is leave-one-out**: an item is left out of its own examples, so a model is never shown
  the answer it is asked for. `--split train` and `--split all` do this, and the report says so; the test split
  is the number to quote.
- **Keyword rules are fitted on train only**, then scored on test.
- **`--zero-shot` is an ablation, not the benchmark.** It leaves the examples out, is recorded in the result
  (`protocol.zero_shot`), named in the file (`-zeroshot-`) and stated at the top of the report, and is never
  comparable with a standard run.

Where the examples go depends on the runner: in the system message for `ollama:`, before the input for
`llamacpp:` (with the answer as its option letter), and in each question's `instructions` for `systemone:` and
`jev` (the System One API has no separate system prompt; only that question's answers are shown). Every result
JSON carries a `protocol` block (split, train examples in the prompt, zero-shot, leave-one-out), and the report
states it.

`crew-chief taskbench` runs `test` by default and names result files
`taskbench-<task>-<split>-<stamp>`. `dev` and `heldout` are the old names for `train` and `test` and are still
accepted. **Results from before 2026-10-31 were scored zero-shot on `dev` or `heldout` and are not comparable
with the standard protocol.**

Suites: `message-routing`, `mail-triage`, `receipt-category` and
`schema-extraction`. The first one's keyword rules were fitted to all of its
original 30 items, so those are train and its 10 newer items are the test
split; the other three have 16 train and 8 test items each, with rules written
from the train items. The gap between a runner's train and test accuracy is the
overfit: the keyword baseline on `receipt-category` scores 1.00 on train and 0.38 on
test category.

## Clockwork list sorting

Clockwork's lists are categorized, and its AI categorize actions ask a local model
to sort items into those categories. The `clockwork-*` suites measure how well a
model does that, one suite per list, each with a single `category` choice
question whose options are the list's real categories:

| Suite | Labels | Test items |
|---|---|---:|
| `clockwork-grocery-type` | 12 grocery types (Meat ... Frozen), as in `_ai_categorize` | 24 |
| `clockwork-shopping-type` | 16 consumer-goods types (Tops ... Electronics) | 16 |
| `clockwork-watch-category` | Movies, TV Shows, Anime, Documentaries | 30 |
| `clockwork-listen-category` | Albums, Podcasts, Audiobooks, Radio, Artists | 30 |
| `clockwork-read-category` | Books, Articles, Papers, Comics | 30 |
| `clockwork-todo-category` | Tasks, Projects, Errands, Goals, Hardware | 30 |
| `clockwork-invest-category` | Stocks, ETFs, Crypto, Bonds, REITs, Themes | 30 |

Every label has train and test items. Items are generic names or well-known
public titles, never entries from a real list; keep it that way. If a Clockwork
list gains a category or type, add it to the matching suite so the benchmark
keeps testing what the list uses.

```bash
for t in benchmarks/decisions/clockwork-*.json; do
  crew-chief taskbench "$t" --split all --runner rules --runner ollama:qwen2.5-coder:7b
done
```

## Runners

| Runner | How it answers | Probabilities |
|---|---|---|
| `rules` | keyword rules from the task file | no |
| `bayes` | a Bayesian prior fitted on the train split: naive Bayes per question plus the joint over answer combinations | no |
| `bayes:<runner>` | that runner's answer weighed against the prior (posterior ∝ prior × the runner's probabilities; a runner without probabilities counts as 0.9 for its answer) | as the runner |
| `ollama:<model>` | one call per item, reply constrained to a JSON schema | no |
| `llamacpp:<model>` | one call per question, reply constrained to one option letter | yes, from token log-probs |
| `systemone:<model>` | local decision model via Ollama's `/v1/systemone` (Nimble, Tev1, Clef) | yes, from the model |
| `jev[:<model>]` | TypeSafe's hosted API (`TYPESAFE_API_KEY`) | yes, calibrated by the vendor |

Prompts state each question and every allowed value **before** the input (for
`ollama:` as a system message, so the prefix is also cacheable), then show the
item. On the Clockwork watch suite this order took `qwen2.5-coder:7b` from 0.45
to 0.80 accuracy against input-first prompting, so results from before
2026-10-30 are not comparable.

Metrics: accuracy and invalid answers per question, median and p90 latency per
item, and the multi-class Brier score where probabilities exist (lower is
better; it rewards being confident only when right).

## Backlog triage

`backlog-triage.json` has one `repo` question with an `unknown` option and
models Clockwork's To Code auto-sorting. A group follows from the selected
repository rather than being inferred separately. Its test split has 78
entries. See [decision-model-selection.md](decision-model-selection.md#backlog-triage-sorting-an-entry-into-a-repository).

## Aggregate score

`taskbench` and `routebench` add a `score: <profile>` column that combines
accuracy and latency under a scoring profile (`config/scoring-profiles.toml`:
`interactive`, `batch`). The score ranks; the Pareto front, confusion matrices and
sensitivity table decide whether a ranking means anything. See
[decision-model-selection.md](decision-model-selection.md#aggregate-score).
`--profiles PATH` selects another file and `--no-score` omits the columns. Speed is
partly relative to the fastest and slowest performer in the same report. Tune
profiles and start runs from the browser with `crew-chief benchui`.

## Theme

The reports (`latest.html`, `test-bench-latest.html`), the routebench chart and the
bench interface use the portfolio system themes. They follow the system light or
dark setting until you pick one in the switcher (Midnight, Daylight, Ember, High
contrast), or add `?theme=ember` to a URL. The colours are defined in
traction-control (`docs/system-theme.md`). Generator CSS must use `var(--token)`
names, never literal colours; `tests/test_theme.py` enforces it and checks the
vendored copy in `src/crew_chief/theme/` against the source. Refresh it with
`python3 ../traction-control/scripts/render_portfolio_theme.py --install src/crew_chief/theme`.
A standalone chart SVG cannot read the page's theme and falls back to Midnight; it
follows the theme when inlined in a page.

A report embeds the portfolio theme from the day it was generated. After a theme change, run
`python3 scripts/rerender_reports.py` to rebuild the saved reports from their JSON (`--check` lists the
out-of-date ones); nothing is re-measured.

## Confusion matrices

Each result file also carries, for every runner and question, a confusion matrix:
rows are the expected label, columns what the runner answered, so the diagonal
is correct and each off-diagonal cell names a specific mix-up (for example
Documentaries sorted as Movies). Recall per row and precision per column sit on
the matrix; an `invalid` column appears when an answer fell outside the allowed
values. The JSON result keeps the raw counts and per-label precision, recall and
F1 under `questions.<id>.confusion`. Read the matrix before the accuracy: it
shows whether errors are spread out or concentrated in one confusable pair.

## Choosing a model: quality against time to inference

A decision model's accuracy is only half the answer; each call costs time, and
using one model to choose another costs a second call. `crew-chief routebench`
scores that trade-off directly, on the single-question suites:

```bash
crew-chief routebench benchmarks/decisions/clockwork-*.json \
  --router systemone:clef-flash \
  --candidate systemone:tev1 --candidate systemone:clef-flash \
  --candidate systemone:nimble --candidate systemone:clef
```

Every candidate runs once on every item. Then these strategies are scored on the
**held-out** items, each by accuracy, macro-F1 (from its confusion matrix) and
mean, median and p90 latency per item:

| Strategy | What it does |
|---|---|
| `single:<m>` | always ask one candidate: the baselines a router must beat |
| `lookup` | the candidate with the best train accuracy for the task; no extra call |
| `route:<router>` | a router model picks a candidate; the options carry each candidate's train accuracy and median latency, so it chooses from evidence, not names. Cost: router call + chosen call |
| `cascade@<t>` | ask the fastest candidate; if its top probability is under `t`, ask the next fastest. The candidate's own probabilities are the prior that decides whether to escalate |
| `oracle` | the fastest candidate that was right; an unreachable bound |

The report (`results/routebench-<stamp>.{md,svg,json}`) has a table sorted by mean
latency with a `*` on every strategy that no other beats on both accuracy and
latency (the Pareto front), an SVG scatter of accuracy against log latency, the
per-task accuracy, the router's confusion matrix against the *fastest correct*
candidate, and the routed answers' per-task confusion matrices. A strategy's
latency is composed from the measured per-call times, never re-run. Profiles shown
to the router come from train items only. A router must beat both `lookup` and the
best `single:` on the Pareto front to be worth its extra call.

## Decision models and Jev

Jev ([TypeSafe AI](https://typesafe.ai/blog/introducing-system-one-models-and-jev),
launched 2026-09-15) is a "System One" model: it never writes text. It takes a
state and typed questions and returns, for each, a choice, score, or yes/no
with probabilities, trained with reinforcement learning for calibrated
decisions. The vendor reports 70–500 ms per call. It is hosted only — no open
weights, no customer fine-tuning — so in this portfolio it is a **reference
point**, not a backend:

- Run it only on synthetic task data, opt-in, with the key held as a secret.
  It is metered, and its compliance posture is not established.
- Use it to answer "how good can a decision model be on this task?" and to
  calibrate what local options must reach.

### Local decision models (Ollama 0.35+)

Ollama 0.35 added a `/v1/systemone` endpoint modelled on Jev's API, and
decision models that run on it locally: **Clef Flash** and **Clef**
(Cloudflare; Clef also judges images), **Nimble** (Bespoke Labs) and **Tev1**
(Together AI). Ollama reports them with a `decision` capability; they answer
typed questions and are not chat or tool-calling models. The `systemone:<model>`
runner scores them with the same task files.

On message-routing (`results/taskbench-message-routing-20261022-systemone.md`)
Clef Flash answered all three questions in one 120 ms call at 0.97/1.00/0.93
accuracy and the best calibration measured (Brier 0.062), ahead of qwen3:14b
as a chat model (421 ms, no probabilities). This is the local decision-model
path; Jev remains an external reference.

The `llamacpp` runner is the earlier local analogue: a fixed label set, one
constrained token, and a probability per option. First results
(`results/taskbench-message-routing-20261021.md`) show the trade-off: ~65 ms
per question with probabilities, but lower accuracy than a free reply from the
same model, because a single token leaves no room to reason.

## Local path: fine-tuning for explicit output selection

What makes a decision model good is training on the output format itself:
select one option from a closed set, with calibrated probabilities. Locally:

1. Grow the task suites (several tasks, a held-out split per task) so there is
   training data and an honest test set.
2. Fine-tune a small model (LoRA on a 1.7B–4B instruct model, or an encoder
   classifier) to answer with the option token directly, trained with
   log-loss so its probabilities are calibrated.
3. Export to GGUF, serve with llama.cpp, and score it with `taskbench` against
   the base models, the rules baseline, and Jev.
4. Record the winner per task in the serving policy.

See `BACKLOG.md` for the tracked items.

## Calibration and fitted fusion

`bayes:<runner>` is `posterior ∝ prior × likelihood`. `crew-chief calibrate` reads saved results (no model is
run) and reports accuracy, Brier score and expected calibration error for the model alone and fused:

```bash
crew-chief calibrate benchmarks/decisions/<suite>.json --test results/<test run>.json \
    --train results/<train run>.json
```

With `--train` (a `taskbench --split train` run, scored leave-one-out) it also picks one exponent for the
likelihood and one for the prior by Brier score on train, and scores them on test.
