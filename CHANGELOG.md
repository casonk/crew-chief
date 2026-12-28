# Changelog

All notable changes to `crew-chief` are documented here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/) and the project
uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

- Web pages are wider on desktop: the portfolio content width is now 90rem (was 70rem).
- Web pages use the portfolio's one content width (70rem), so pages line up with each other on desktop.
- CI uploads the wheel and sdist (kept 14 days) when the packaged files change.

### Changed
- Larger held-out decision suites: backlog-triage 92 (more vague and two-repository entries), Grocery and
  Shopping 30 each, message-routing 30. Earlier scores on these suites are not comparable item for item.
- CI: jobs are skipped when a change cannot affect them (rules in `ci.yml`).
- Upgrade the in-cluster registry to 3.1.2 (security fixes), and record Cilium 1.20.5 with the upgrade steps in
  `docs/k3s-cilium-pilot.md`.
- `deploy/deploy.sh` uses `set -eEuo pipefail` so an ERR trap also fires for failures inside functions (the deployment-modes contract), with a test.
- Deployment modes for the listener behind one setting: `deploy/deploy.sh [--mode dev|host|k3s] up|down|status|verify|mode`, with the mode from `--mode`, `CREW_CHIEF_DEPLOY_MODE`, or `config/deploy.local.env` (example: `config/deploy.example.env`, gitignored), defaulting to `dev`. Only `k3s` touches kubectl, podman or a cluster. `k3s up` stops the host listener first (two listeners would answer every email twice) and restores it if any step fails; `build-image.sh` refuses uncommitted `src/`. `docs/deployment.md` explains each mode and how to switch.
- Deliver images to K3s through an in-cluster registry instead of `sudo k3s ctr images import`:
  `deploy/k3s/install-registry.sh`, a one-time `enable-registry-mirror.sh`, and `push-image.sh`. Only the node
  may reach the registry. `build-image.sh` now pushes with no sudo, and the listener pulls
  `localhost:5000/crew-chief-listener:pilot`.
- Add observability for the K3s cluster: the Hubble UI, Hubble and Cilium Prometheus metrics, a small
  Prometheus that scrapes them, the Hubble CLI installer, and a localhost-only port-forward helper
  (`deploy/k3s/observability.sh`, `forward.sh`, `install-hubble-cli.sh`). Nothing is exposed on the network.
- Log what the listener decides about an ignored or already-handled email once per process instead of on
  every poll. Ignored mail stays unread, so it came back every 30 seconds, and its repeated warnings would
  have held the log policy at DEBUG for good.
- Add a log degradation policy to the listener (`crew_chief.log_policy`): it starts at DEBUG
  (`--log-start`), steps down one level after each 24 hours (`--log-degrade-after`) without a warning
  or error, never goes below `--log-level`, and returns to DEBUG on any warning or error.
- Fix the K3s pilot after its first run: the API server no longer binds loopback only (Cilium's pods could
  not reach it), `apply.sh` refuses to run on a cluster that is not ready, and `verify.sh` fails instead of
  reporting blocked probes `ok` when it has no pod to probe.
- Add a prepared K3s and Cilium pilot for the listener (`deploy/k3s/`, `docs/k3s-cilium-pilot.md`):
  an unprivileged pod with default-deny egress to four named hosts, a confined command allowlist,
  and credentials held in Secrets read once from the vault. Not yet run on a cluster.
- Record the first live coding and OCR results for `qwen3.5:27b`. The nine-case repair sweep
  passed 1/9 at a 120 s agent cap (six timeouts), 2/9 at 300 s and 0/9 in a second 300 s run
  (one timeout, four trials that never edited). Only the first 300 s run is contaminated, and
  only for its first three cases: `ecu leases` shows an `ffmpeg` stream overlapping its first six
  minutes of agent time. In the second run the only outside process (`ffmpeg`) ran in the first
  47 s, during preflight, so its timing is clean. About 95% of the contention `ecu` reported in
  both runs was the benchmark's own Ollama runner (`llama-server`), which the lease did not
  know was its own. The same pair of 300 s runs, with different cases passing, shows that one run
  is too noisy to rank models. On the six-case synthetic OCR suite the vision model passed 6/6
  and Tesseract 3/6.
- The benchmark launcher passes `--own-gpu-process ollama --own-gpu-process llama-server` and
  `--max-wait 2h --on-busy fail` to `ecu run` (`CREW_CHIEF_LEASE_MAX_WAIT` changes the limit), so
  its own model is no longer reported as contention and a busy GPU ends in a clear failure
  instead of a hang. Its quiet-GPU check ignores the Ollama runner for the same reason.
- `scripts/test_benchmark.py` saves every finished trial to `<out>.partial.json`, and
  `--resume` (with the same `--out`) continues from it instead of repeating the sweep. Resuming
  refuses trials recorded under another timing tier or for a changed task, and a fresh run
  refuses to overwrite a leftover partial file.
- Historical-case reviews (three test runs per case, about 9 minutes for the public suite) are
  cached for 14 days in `results/.review-cache.json`, keyed by the commits, test patch, test
  command and Python version. `--no-review-cache` forces a fresh review.
- Add a pixel-first OCR benchmark with a six-case reviewed synthetic receipt
  suite, Tesseract and Ollama vision runners, CER/WER plus field scoring, and
  separate infrastructure-error reporting.
- Expand the five Clockwork To-* category benchmarks to 30 held-out sorting
  items each, adding 102 synthetic or public-title cases without changing the
  train examples or keyword rules. To Code repository sorting already has 78.
- Expand the reviewed public historical-repair benchmark from four to nine cases. The
  new crew-chief cases cover file-tool path confinement, strict listener TOML types,
  configured hot storage, Signal one-time-code marker handling, and Gmail reply filtering.
- The Signal listener skips `signal-cli receive` while a downloader is waiting for a 2FA reply (a marker file in `$XDG_RUNTIME_DIR`); reading Signal at the same time consumed the reply and made the download time out.

- Storage tiers: a `hot` directory set in `storage.toml` is used as it is. The Podman volume was looked up anyway, so a configured hot tier still failed on a machine without that volume.
- Security: the bench UI no longer lets a cancel or shutdown signal more than one benchmark process group. `os.killpg(1, sig)` is `kill(-1, sig)`, which signals every process the user owns and ends the whole login session. `cancel`, `shutdown` and the cancel-while-starting path now go through `signal_group`, which refuses any pid that is not a real `int` greater than 1 or is the server's own group (a `MagicMock` converts to 1, so a test that left a mocked process in the job table could do this).
- The listener config is stricter about its shape: a section that is not a table (`llm = 5`, `listener = "x"`) is a `ConfigError` naming the section (it was a raw `TypeError`, or silently ignored), and an integer or number key no longer accepts a boolean (`poll_interval_seconds = true` was read as 1).
- Security: `read_file` and `write_file` now confine the model to `agent.allowed_paths`. The check compared the raw path text with `startswith`, so `<allowed>/../elsewhere` and a sibling such as `<allowed>-other` passed, for writes as well as reads. Paths are now resolved (`..` and symlinks followed) and must lie inside an allowed directory, by whole components; a path with an embedded NUL is refused instead of raising. An `allowed_paths` entry is a directory, not a text prefix: `/srv/dat` no longer admits `/srv/data`. Deployments that rely on the old behaviour to reach outside the listed directories must list those directories.
- Re-vendor the portfolio theme fallback: the top bar's theme menu offers This site / Everywhere and "Follow the global theme".
- The result store labels every decision benchmark with its protocol: `standard` (train examples in every prompt, scored on test), `zero-shot` (ablation) or `earlier` (dev/heldout results from before the train/test protocol). The label is in `/api/store/runs` and shown at the top of the rendered page, so older numbers are never read as comparable with new ones.
- The bench UI accepts the `bayes` runner (and `bayes:<runner>`) and lists it with the baselines.
- The weekly benchmark timer also runs the decision suites (`storage decision-bench`): the `rules` and `bayes` baselines every week and each System One decision model on its storage tier's cadence (hot weekly, warm 30 days, cold 90), slow models included. Its last run is kept per model as `last_decisions`.
- Add a Bayesian runner. `bayes` fits a prior on the train split alone (Laplace-smoothed label counts, multinomial naive Bayes over the input's words, and the joint over answer combinations so a combination train never shows is unlikely) and scores test; train items are scored leave-one-out. `bayes:<runner>` fuses a model's answer with that prior (posterior ∝ prior × the model's probabilities). On the test splits the prior alone is weak on a 27-way task (0.19 on backlog-triage) and fusing it with `clef-flash`, `tev1` and `nimble` is neutral on message-routing and slightly worse on backlog-triage, so it is a baseline to beat, not a default.
- System One models now get the train examples in front of the input inside `state` (the API has no system prompt). Measured on the test splits this beat putting them in each question's instructions, which was worse than zero-shot for `nimble` (0.32 against 0.70 on backlog-triage).
- Record a second `backlog-triage` run: the decision models are near-deterministic (0 answer changes for `clef` and `clef-flash`), so repeating adds nothing, and `clef-flash`'s wrong answers on vague entries are low-confidence, so the 0.6 gate files all six as `unknown` (`results/backlog-triage-clef-flash-vague-20261031.md`).
- Correct `docs/serving-policy.md`: a `systemone` task is no longer only recorded. The listener asks the `message-routing` decision model when `[llm] decision_gate = true` and uses its fallbacks; chat tasks have read the policy for the listener's model chain since per-task routing landed.
- The result store imports the other result kinds: test-bench results (pass rate, agent seconds, one answer per trial), inference-speed runs (`bench-*.json`, tokens per second and time to first token) and engine-matrix and serving-feature runs, so every JSON file in `results/` is now in the store. `measures` gains `tps` and `extra`; the store rebuilds itself when its schema version changes. Charts and tables pick the run's metric (accuracy, or tokens per second for a speed run) and omit empty columns; the scatter says plainly when a run has no latency to plot.
- The Weekly report's Charts section has one chart per prompt and a single scale selector (throughput in tokens per second, time to first token on a log scale, or on a linear scale) instead of a throughput chart and a log-scale TTFT chart for each prompt. The choice is remembered in the browser, and with JavaScript off every view shows. Short bars no longer carry an unreadable label inside them; the value stays in the column beside the bar.
- One strip of views per result instead of two overlapping switchers: `html · json · md · svg · bars · csv`, each name once, the current one marked, in the viewer bar and under the top bar of an HTML report. A view is the saved file when there is one and an on-demand rendering from the result store otherwise (`json` is only ever the saved data). The viewer bar no longer repeats "All files" (the strip has it), and the stored-result page no longer repeats its title.
- Renderings open as themed pages for a browser instead of raw text: `/render/<run>/<chart>.<format>` for `md`, `csv`, `json` and `svg` (and the root URLs of saved `.md`, `.json` and `.svg` files) return a page with the top bar, theme, view strip and a raw link when the request asks for `text/html`; a script, or `?raw=1`, still gets the file. CSV is shown as a table. `/files/` stays raw.
- Chart labels no longer overprint: the routebench chart uses the same label placement as the stored-result charts, and `scripts/rerender_reports.py` redraws saved charts drawn before it.
- The New run form has category buttons for the candidates (runners) and the routing models, like the suites: All, one per category that list has (Coding, Workhorse, System 1, with counts) and None. A model's category is the new optional `role` of its serving-policy entry (`coding`, `workhorse` or `system1`), else a guess from its name (System One models, names with "code", the rest workhorse); a System One model counts as System 1 whichever API serves it. `/api/models` returns the category of every runner spec as `groups`.
- Fix a cancel that was lost: a click on Cancel in the moment between a job being marked running and its process starting set the flag but killed nothing, so the job ran to completion. The worker now checks the flag once the process is registered. This was also the cause of an intermittently failing job-cancel test.
- The Weekly report and the Test bench now share one page base and one in-page report nav (`theme.REPORT_CSS`, `theme.report_nav`), so their tops match: same font, tab size, spacing and heading. They had drifted (14px against 16px text, different tab sizes, different margins). The Test bench is also a whole HTML document now. `scripts/rerender_reports.py --force` rebuilds saved reports with the new chrome.
- Every rendering of a result links to the others: a result saved as `.html`, `.json`, `.md` and `.svg` shows format tabs (the current one marked) in the viewer bar and in the strip under the top bar of an HTML report, so you can switch between them in one click. A `latest.html` link offers the renderings of the report it points to, and a result with a single rendering shows no tabs.
- SVG results open in the themed viewer (`/view/results/<file>.svg`) like Markdown and JSON do: the drawing is shown inline, so its `var(--token)` colours follow the page's theme, with the top bar, a way back, a raw link and, for a chart whose data is in the result store, links to its renderings. The SVG is sanitised first (only shapes and text; scripts, styles, images, foreign content, event handlers and external links are removed). The Results tab and All files link to the viewer; the raw `/files/` URL is unchanged.
- Add a result store (`crew_chief/resultstore.py`): one SQLite file in the interface's state folder, built from the `results/` JSON (taskbench and routebench, rebuildable and imported only when a file changes) as long-format rows, and on-the-fly renderings of it (`crew_chief/render.py`): `GET /render/<run>/<chart>.<format>` gives an accuracy-against-latency scatter or accuracy bars as SVG (themed with `?theme=`, or following the viewer's light/dark setting), and per-performer or per-task tables as CSV, JSON, Markdown or a themed HTML page. The JSON viewer links to a stored result's renderings. See `docs/result-store.md`.
- Markdown and JSON result files open in a themed viewer (`/view/results/<file>`, `crew_chief/viewer.py`, stdlib only) instead of raw text: Markdown renders headings, tables, lists, quotes and code with everything escaped and unsafe link schemes dropped, and JSON is a collapsible tree. Both have the top bar, a way back and a raw link; the file list and the Results tab link to them, and the raw `/files/` and root URLs are unchanged.
- Served report pages and the interface now show one theme control, the one in the top bar (a report's own copy is dropped when it is served), and a strip under the bar links back to Bench home, Weekly report, Test bench and All files in place of the small floating button.
- Route bench accepts several routing models: the New run form lists them as checkboxes (plus free-text specs) and a job runs one `routebench` per router, one after the other. The job spec takes `routers`; the single `router` field still works.
- Add `scripts/rerender_reports.py`: rebuild saved `bench-*` and `test-bench-*` reports from their JSON so they carry the current portfolio theme (`--check` lists the ones that do not). A report embeds the theme from the day it was generated, so older ones ignored theme changes; the tracked `bench-*` reports are re-rendered with it. Nothing is re-measured.
- The bench interface now serves older reports with the current theme: a report generated earlier embedded an old copy of the theme (no rotator, menu or newer themes) that clashed with the top bar, so `latest.html` and `test-bench-latest.html` did not follow the system theme. The embedded copy is swapped for the current one when the page is served, the top bar and home link go after the doctype (a report without `<head>`/`<body>` no longer drops into quirks mode), and "All files" is a themed list with the top bar and a way back instead of a bare list.
- Re-model the `backlog-triage` suite on how Clockwork groups work: one `repo` question over 26 synthetic repositories with uneven descriptions and 24 hard entries (typos, two repositories in one sentence, vague, implied), 185 entries in all, plus three active-sorting variants (`backlog-triage-active-25|50|75.json`) that pass a share of each repository's entries as examples and score the rest. `clef` scores 0.89 and `clef-flash` 0.83 against 0.76 for the keyword rules, and examples in the descriptions did not help. See `results/backlog-triage-v2-20261031.md`.
- Add an optional decision-model gate to the listener (`listener_gate.py`, `[llm] decision_gate`, off by default). The serving policy's `message-routing` task classifies each natural-language message, and one it is confident is a notification or small talk skips the chat-model step. Anything else, or any error, continues through the unchanged extraction, allowlist and dispatcher.
- Answer `/_portfolio/*` itself from a vendored portfolio site seam (`crew_chief/portfolio/`), which replaces the old `theme/` copy, so the theme and top bar work with no Caddy in front: the owner-only site store first, then a pinned fallback copy. Add `/.portfolio` (ignored) and `config/portfolio-site.example.toml`. See traction-control `docs/portfolio-sites.md`.

### Added
- An opt-in, metered OpenRouter provider with its own key and an explicit model.
- A `crew-chief-serve-swap` user unit for `serve --swap`, started on demand.
- A Gmail poll timeout now logs where the path to the mail server stopped (DNS, TCP connect, or past both).
- `crew-chief calibrate`: Brier score and calibration error of saved decision runs, and Bayesian fusion weights
  fitted on a train run only.
- `crew-chief store export` and `store import`: the result store as zstd, gzip or plain JSON Lines, and an
  optional Parquet export when `pyarrow` is installed.
- Confusion and everyone-missed views for decision runs, and a separate result store for the private results
  folder.
- The result store imports OCR benchmark reports, shows per-case character, word and field accuracy, and the
  benchmark interface can start an OCR job (under an exclusive ECU lease for GPU runners).

- `OllamaProvider(options=...)` sends Ollama runtime options such as `num_ctx` with every `generate` and `chat` request, so callers with long prompts are no longer truncated at the server default.
- Seven synthetic Clockwork list-sorting suites for `crew-chief taskbench`
  (`benchmarks/decisions/clockwork-*.json`), each with dev and held-out items.
- `taskbench` states every allowed value before the input, reports a confusion
  matrix and macro-F1 per runner and question, and records latency per item.
- `crew-chief routebench` compares single models, a profile lookup, a router
  model, confidence cascades and an oracle on accuracy, macro-F1 and time to
  inference. See `docs/decision-model-selection.md`.
- Scoring profiles (`config/scoring-profiles.toml`, `crew_chief.scoring`): one
  accuracy-and-latency score per use case with hard gates, tie margins and a
  weight sensitivity table, added to `taskbench` and `routebench` reports.
  Speed credit blends an absolute latency curve with one normalised against every
  performer in the same report (`relative_weight`).
- The bench interface and the report pages it serves load the portfolio top bar
  (`/_portfolio/chrome.js`, served by the shared Caddy).
- The bench interface, `scripts/report.py`, `scripts/test_benchmark.py` and the routebench
  chart use the portfolio system themes (Midnight, Daylight, Ember, High contrast; a
  switcher on every page, following the system by default). Colours live in
  traction-control (`docs/system-theme.md`); `src/crew_chief/theme/` is the vendored copy.
- Report pages served by `benchui` (latest.html, test-bench-latest.html, ...) carry a link back to the interface.
- `crew-chief benchui`: a web interface (loopback listener, reached through the shared
  Caddy at bench.crew-chief.internal; user unit via `scripts/install_benchui_systemd.sh`) with profile sliders and a
  live ranking, a form that starts `taskbench` and `routebench` jobs, a one-at-a-time
  job queue with status, logs and cancel, and results linked to the jobs that wrote
  them.

### Fixed
- `storage decision-bench` now records `last_decisions` and applies the warm and cold cadence: untagged policy
  names are matched to the `:latest` entries in the storage state.
- The repair benchmark agent could see only the first 12 000 characters of a file. `read_file` now returns long
  files in parts, a `search` tool finds lines, and reports record the tool set so `--resume` refuses to mix
  trials.

- The weekly benchmark (`scripts/run_benchmark.sh`) now runs under an exclusive
  ECU lease. Without one it shared the GPU with other jobs, recorded first-token
  times of 5-7 minutes and hit the unit's 2 hour limit on 2026-10-25.

### Added

- Serving-policy keys `draft` and `draft_tokens` for draft-model speculative
  decoding; `config/gguf-sources.toml` gains `draft = true` sources and lists
  Qwen3-0.6B. The engine matrix skips draft-only sources.
- `crew-chief serve --swap MODEL...` fronts several policy-served models with
  llama-swap, one endpoint that swaps models on demand.
- `scripts/serving_features.py --draft` accepts a GGUF path; a Qwen3-0.6B draft
  trial on `qwen3:32b` is recorded in the roadmap.
- Serving-policy key `speculative = "ngram-mod"` for `llamacpp` entries;
  `crew-chief serve` passes it as `--spec-type ngram-mod`.
- `scripts/serving_features.py` measures llama-server's prompt-cache reuse,
  parallel slots, KV-cache type and speculative decoding on an idle GPU;
  first results and findings in `docs/local-inference-roadmap.md`.
- `taskbench` runner `systemone:<model>` for local decision models on Ollama's
  `/v1/systemone` endpoint (Clef, Nimble, Tev1). Serving-policy entries and
  evidence for clef-flash, nimble, and tev1. Decision tasks move to
  `benchmarks/decisions/`, leaving `benchmarks/tasks/` to the test benchmark.
- `crew-chief taskbench` — task-based decision benchmarks in the Jev question
  format (choice, score, yes/no) with runners for keyword rules, Ollama
  (JSON-schema output), llama.cpp (single-token answers with probabilities),
  and TypeSafe's hosted Jev. Scores accuracy, invalid answers, latency, and
  Brier calibration. First suite: `benchmarks/decisions/message-routing.json`.
- Serving policy (`config/serving-policy.toml`, `docs/serving-policy.md`): a
  reviewed, evidence-backed backend and configuration per model.
  `crew-chief policy show|check [--live]` validates it and reports drift;
  `crew-chief code` now takes backend, URL, and context from it and refuses
  retired models. `scripts/llamacpp_serving_measure.sh` records a serving
  configuration's GPU memory and generation rate as evidence.
- `scripts/llamacpp_bench.sh` — runs llama.cpp's `llama-bench` (official CUDA
  image, rootless Podman) on the GGUF blobs already pulled into Ollama, and
  saves Markdown and JSONL results. Roadmap phase 3, step 1.
- `crew-chief code` (beta) — launches Claude Code against a local Ollama or
  llama-server endpoint, checks the model supports tool calling, and records
  each session in `~/.local/state/crew-chief/code-sessions.jsonl` for
  session-control. Roadmap in `docs/local-inference-roadmap.md`.
- `cwd` option for `ClaudeCliProvider` and `CodexCliProvider`, so callers can run
  the CLI agent in an empty directory instead of their own working tree.
- `bootstrap.sh` — creates a virtualenv, installs the package in editable mode,
  and verifies the `crew-chief` command runs. Supports `--no-dev`, `--listener`
  and `--venv PATH`.
- `docs/continue-cli.md` and `config/continue/config.yaml.example` — setup for
  running the Continue CLI (`cn`) against the local models, with cloud API keys
  kept out of the config via `${{ secrets.* }}`.

### Changed

- The Ollama image is rebuilt on Ollama 0.40.8 (from 0.20.2), which adds the
  decision-model endpoint and cut per-call overhead on small decisions from
  ~1.1 s to ~0.4 s.

### Fixed

- `crew-chief policy check --live` treated `nimble` and `nimble:latest` as
  different models; untagged names now mean `:latest`, as in Ollama.

- The README documented a bare `pip install -e .`, which PEP 668 causes current
  Debian, Ubuntu, Arch and openSUSE to refuse outright. Both the test setup and
  the client-install instructions now go through a virtualenv.

## [0.1.0] — 2026-04-04

### Added

- `Containerfile` — Podman image wrapping `ollama/ollama:latest`, exposing port 11434.
- `src/crew_chief/client.py` — zero-dependency `CrewChiefClient` wrapping `/api/generate`,
  `/api/chat`, `/api/tags`, and health-check endpoints.
- `src/crew_chief/cli.py` — `crew-chief` CLI with `generate`, `health`, and `models` subcommands.
- `scripts/start.sh`, `stop.sh`, `status.sh`, `pull_model.sh` — Podman lifecycle helpers.
- `config/ollama/config.env.example` — Ollama environment variable template.
- `config/downstream-repos.toml` — tracked downstream consumer inventory.
- `tests/test_client.py` — offline unit tests for the Python client (all mocked, no Ollama required).
- Baseline governance files: `AGENTS.md`, `LESSONSLEARNED.md`, `CONTRIBUTING.md`,
  `CODE_OF_CONDUCT.md`, `SECURITY.md`, `.editorconfig`, `.pre-commit-config.yaml`,
  `.github/workflows/ci.yml`, and GitHub issue/PR templates.
- `docs/contributor-architecture-blueprint.md` and diagram starters.
