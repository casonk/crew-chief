# BACKLOG.md

Portfolio backlog for this repository. Pending items are candidates for execution —
manually or via crew-chief. Entries sourced from archility audit are tagged
`[archility:YYYY-MM-DD]`; manual entries use `[manual:YYYY-MM-DD]`.

The archility twice-weekly job populates this file automatically via `archility audit --write-backlog`.
To execute a backlog item with crew-chief: `crew-chief agent "Work on item: <item text>"`.
Mark items `[x]` when complete and move them to Done.

## Pending

- [ ] [manual:2026-11-30] **Move K3s from 1.36 to 1.37 once a stable Cilium release lists Kubernetes 1.37.** Cilium
  1.20 lists 1.33 to 1.36 and 1.21 was still a pre-release on 2026-11-30. First read the Kubernetes 1.37 urgent
  upgrade notes and back up the K3s datastore. The upgrade needs root, so hand it over as one script with `--dry-run`.
  Upgrade steps for Cilium and the registry are in `docs/k3s-cilium-pilot.md`.
  Checked 2026-12-23: the stable Cilium compatibility page (1.20) still lists 1.33 to 1.36. **Requires human:** wait
  for a release that lists 1.37, then run the root upgrade script.

- [ ] [manual:2026-11-15] **Watch the first scheduled K3s-trigger runs, then close this.** The daily FRED refresh
  (Monday 07:27), the Schwab token feeder (Monday 16:15) and the tradility refresh that follows it (about 16:34),
  and the weekly Zillow refresh with its README pull request (Saturday 08:00) have only been run by hand so far.
  Check `journalctl --user -u <unit>` for a "started job" and a "succeeded" line, the data files' modification times,
  and, for Zillow, that the publish post-step still opens its PR. The hourly shock-relay digest and the 30-minute poll
  have already fired on schedule.
  Checked 2026-12-23: the Schwab token feeder, the tradility refresh, the hourly digest and the Zillow refresh
  (including its publish step) have succeeded on schedule. The FRED refresh has not: from at least 2026-12-16 its
  unit fails with `CHDIR` because `WorkingDirectory` in the installed `fred-public-data-refresh.service` points at a
  folder that does not exist. **Requires human:** correct that unit in fred-public-data, reinstall it and watch one
  run.

- [ ] [manual:2026-11-15] **Name the trigger drop-in `zz-k3s-run.conf` and check the effective `ExecStart` in the
  zillow-public-data, fred-public-data and shock-relay hand-overs.** They still install `20-k3s-run.conf` without the
  check that `handover.sh pod-on` in tradility now has (copy it from the `triggered` scaffold in traction-control). A later
  `local.conf` that sets `ExecStart` would silently beat the old name, as it did once for tradility. About 20 minutes
  each; re-run `deploy/deploy.sh --mode k3s up` in the repository afterwards.
  Checked 2026-12-23: all three repositories still install `20-k3s-run.conf`; each installed unit's effective
  `ExecStart` is currently the K3s `run-job.sh`. **Requires human:** change the three repositories' hand-over
  scripts and redeploy each.

- [ ] [manual:2026-11-15] **Reboot once and confirm everything comes back.** K3s and Cilium, the registry mirror, the
  loopback forwarders and bridges (GPS trace, intake extractor, torrent web UI and its Transmission RPC forwarder), the
  trigger drop-ins and timers, and the Schwab token feeder. Then `deploy/deploy.sh --mode k3s status` in each repository
  and its `verify.sh`. Also covers the pending check that the SSH key loader unit starts at login.
  Checked 2026-12-23 after the 2026-12-22 reboot: K3s is active and the node Ready, the listener, locility, intake
  and torrent pods are running, the loopback bridge sockets are active, `sshility-load.service` ran at login, and
  this repository's `verify.sh` passes. **Requires human:** run the other repositories' `verify.sh` (they create
  probe pods in the cluster) and check the token feeder's first run after the reboot.

- [ ] [manual:2026-11-15] **Torrent web UI in K3s: confirm from the phone, and decide on the restart button.** The pod
  reaches Transmission through a user socket on the pod-network address; adding a magnet and pausing a torrent should
  work as before. The "Restart Transmission service" button is hidden in K3s mode because it needs host `sudo`; if it
  is missed, add a narrow host-side helper rather than giving the pod privileges.
  **Requires human:** test from the phone and decide whether the restart button is wanted.

- [ ] [manual:2026-11-13] **K3s and Cilium listener pilot, phase 2.** Phase 1 is proven (2026-11-15):
  `verify.sh` passes all nine probes, a trusted request is answered from the pod, an untrusted sender is
  ignored. Open: disable the host `crew-chief-listener.service` so it cannot poll the same mailbox, find the
  cause of the intermittent 30 s `check_inbox` timeouts (about 20 on 2026-11-14), then Signal and a route to
  the host's local models.
  2026-12-23: the host `crew-chief-listener.service` is already disabled and inactive, and `verify.sh` passes. Three
  30 s timeouts were logged from 2026-12-21 to 2026-12-23; Hubble keeps only minutes of flows, so their cause is
  unknown. A timeout now logs whether DNS or the TCP connect to port 993 failed. **Requires human:** rebuild and
  roll out the listener image, read the next timeout's `Path check`, and set up Signal (account state) and a route
  to the host's models (a change to the pod's network policy).

- [ ] [manual:2026-11-10] **Time the vision OCR run under an ecu lease.** The first
  `qwen3.5:27b` run took a median 42 s per image with no GPU sampling during it. Run
  it through `ecu run --own-gpu-process ollama --own-gpu-process llama-server` after a
  warm-up call (a changed measurement condition, not a repeat), and compare smaller vision models.
  **Requires human:** run the vision models on an idle GPU.

- [ ] [manual:2026-11-10] **Calibrate OCR on consented real scans.** The
  synthetic receipt suite is reproducible and safe to publish, but does not
  reproduce every camera, thermal-paper, handwriting, perspective, or printer
  artifact. Build an ignored local manifest of redacted real receipts, keep its
  images and reports private, compare Tesseract with the selected vision model,
  and set promotion thresholds only after synthetic and real results agree.
  **Requires human:** choose, redact and consent to real receipt scans.

- [ ] [manual:2026-11-01] **Calibrate the Bayesian fusion.** `bayes:<runner>` multiplies a model's probabilities
  by the train prior and was neutral to slightly worse. Check each model's calibration (Brier, reliability) before
  weighing it; try tempering the model's likelihood or the prior (a weight on each) and fit the weights on train only.
  2026-12-23: `crew-chief calibrate` reports Brier and calibration error from saved runs and fits the two weights on
  a train run. On the 2026-12-20 test runs the plain fusion made every model worse on backlog-triage (Brier 0.16 to
  0.45) and better on message-routing. No standard-protocol train run is saved, so no weights are fitted yet.
  **Requires human:** run `taskbench --split train` for the decision models on an idle GPU, then `calibrate
  --train`.

- [ ] [manual:2026-10-31] **Parquet export for the result store.** Optional, only when `pyarrow` is installed (ask
  before installing it; crew-chief stays stdlib-only). Useful for pandas or DuckDB analysis of `measures` and
  `answers`; no speed gain at the current 6 MB of results.
  Built 2026-12-23: `crew-chief store export DIR --format parquet`, tested against a stand-in for `pyarrow`, which
  is not installed here. **Requires human:** approve installing `pyarrow`, then run the export once against the real
  library and close this.

- [ ] [manual:2026-10-31] **Serve reports from the store.** `report.py`, `test_benchmark.py` and `routerbench.render_svg`
  still write themed HTML and SVG at generation time (and `scripts/rerender_reports.py` exists to refresh them).
  Once the store covers their data, serve them from `/render/` and stop writing static copies.
  Not started 2026-12-23: the store does not hold the trial details or the speed report's charts, and the committed
  HTML and SVG files can be read without the server. **Requires human:** decide whether those static copies may stop
  being written before the renderers are built.

- [ ] [manual:2026-10-31] **Grow the hard kinds of the backlog-triage suite.** A second run was identical, so
  repeating adds nothing; what is missing is more entries. `clef-flash` answers a repository for every vague
  entry but with low confidence, and the 0.6 gate files all six as `unknown` at a 6% cost
  (`results/backlog-triage-clef-flash-vague-20261031.md`). Add more vague entries and entries that name two
  repositories (the hardest kind, best 0.83), re-run the four decision models, and check that the gate
  still covers `clef-flash` before Clockwork's default model changes.
  2026-12-23: added 6 vague and 8 two-repository entries to the held-out split (92 items; train and rules
  unchanged). **Requires human:** re-run the four decision models on an idle GPU and check that the 0.6 gate still
  covers `clef-flash`.

- [ ] [manual:2026-10-30] **Finish growing the Clockwork sorting suites and repeat the runs.**
  The five To-* category suites now have 30 held-out items each and To Code has
  78. Grocery still has 24 and Shopping 16, so grow those two to at least 30,
  then run each configuration three times and report the spread. The previous
  small splits let one item move a score by several points. See
  `docs/decision-model-selection.md`.
  2026-12-23: Grocery and Shopping now have 30 held-out items each. **Requires human:** run each configuration three
  times on an idle GPU and report the spread.

- [ ] [manual:2026-10-30] **Try selection with a chat-model tier.** The 2026-10-30
  router run found nothing to choose between four similar System One models. Add
  `ollama:qwen3:14b` and `ollama:qwen3:32b` as `routebench` candidates and test
  whether a cascade (`tev1` first, escalate on low confidence) buys accuracy that
  is worth the added latency; also try `tev1` as the router.
  **Requires human:** run `routebench` with the chat models on an idle GPU.

- [ ] [manual:2026-10-30] **Record the Clockwork categorize task in the serving
  policy.** Add a `[tasks."clockwork-categorize"]` entry (`systemone`,
  `clef-flash`) citing `results/taskbench-clockwork-sorting-20261030.md` once the
  held-out set above is large enough to support a `beta` status. Clockwork's
  `_ai_categorize` calls Ollama's chat endpoint today; switching it is a change in
  the Clockwork repository.
  The held-out suites are now large enough, but the new Grocery and Shopping items have not been run. **Requires
  human:** the idle-GPU re-run above, then add the entry citing it.

- [ ] [manual:2026-10-15] **Ask GitHub Support to purge pre-rewrite commits** — this
  repository's published history was rewritten (most recently on 2026-10-15,
  to remove per-commit AI attribution trailers). GitHub keeps serving the old
  commits to anyone with a hash, and through the read-only `refs/pull/*` refs
  of earlier pull requests, until Support garbage-collects them. The request
  is filed once for the whole portfolio from traction-control's backlog; mark
  this done when an old hash returns 404 here. Never push an old clone's
  history back.
  **Requires human:** a GitHub Support request, filed from traction-control's backlog.

- [ ] [manual:2026-10-21] **Rotate the OpenAI API key used by the Continue CLI.**
  The previous key sat in plain text in `~/.continue/config.yaml` and was
  exposed in an agent session transcript. The config now references
  `${{ secrets.OPENAI_API_KEY }}`, so rotation touches one file: create a new
  key in the OpenAI dashboard, replace the `OPENAI_API_KEY=` line in
  `~/.continue/.env` (mode 600), check it with a free `GET /v1/models`, then
  revoke the old key. See `docs/continue-cli.md`.
  **Requires human:** create and revoke the key in the OpenAI dashboard.

- [ ] [manual:2026-10-21] **Roadmap phase 2: OpenCode frontend.** Add
  `crew-chief code --frontend opencode` against Ollama's OpenAI-compatible
  endpoint and a session-control scanner for OpenCode's session store. See
  `docs/local-inference-roadmap.md`.
  **Requires human:** approve installing OpenCode. Its published configuration has changed shape and documents no
  way to pass it without a file, so the launcher and the session-control scanner (that repository) need the
  installed program to verify against.

- [ ] [manual:2026-10-21] **Roadmap phase 2: Codex `--oss` and OpenRouter.**
  Pull `gpt-oss:20b` and re-test `codex --oss` (a `qwen3:14b` trial made no
  edits). Add OpenRouter as an opt-in metered provider with the key held as a
  secret, for comparing local models with larger open-weight siblings.
  2026-12-23: the OpenRouter provider is built (`provider = "openrouter"`, or `agent --provider openrouter --model
  vendor/model`), never in a default chain, and never sent the OpenAI key; it has not been called live. **Requires
  human:** create the OpenRouter account and key (metered), and pull `gpt-oss:20b` and re-test `codex --oss` on an
  idle GPU.

- [ ] [manual:2026-10-21] **Roadmap phase 3: remaining backends.** `llama-server`
  is served per policy (`crew-chief serve`) and its prompt cache, parallel
  slots, KV quantization and speculative decoding are measured
  (`scripts/serving_features.py`). Left: a systemd unit for `serve --swap`, a `qwen3:32b` entry at a shorter context that fits the 0.6B draft (2.4x on structured output; measure first), an `ngram-mod`
  measurement on the model that serves structured tasks (the policy key
  exists), and the ExLlamaV3 / TabbyAPI container
  with the same benchmark. Ship as beta even if gains are small.
  2026-12-23: the `serve --swap` unit is done (`scripts/install_serve_swap_systemd.sh`, start on demand; rendered,
  not installed). **Requires human:** the `qwen3:32b` draft and `ngram-mod` measurements on an idle GPU, and pulling
  and benchmarking the TabbyAPI container.

- [ ] [manual:2026-10-21] **Jev reference run** (lower priority now that local
  decision models exist). With TypeSafe early access, run
  `taskbench --runner jev` on the synthetic suites only and record it as the
  decision-model reference; key held as a secret, metered.
  **Requires human:** TypeSafe early access and a metered API key.

- [ ] [manual:2026-10-21] **Fine-tune a local decision model.** LoRA-tune a small
  instruct model (or train an encoder classifier) to answer with the option
  token under log-loss, export GGUF, serve with llama.cpp, and compare with
  base models, rules, and Jev on held-out data.
  **Requires human:** approve installing the training packages and give it idle GPU time.

- [ ] [manual:2026-10-22] **Enable the listener decision gate.** The gate is
  built (`listener_gate.py`, `[llm] decision_gate`, off by default): the
  `message-routing` decision model drops messages it is at least 80% sure are
  notifications or small talk, and everything else takes the existing path.
  Clef Flash beat the chat models on message-routing at 120 ms per call, but the
  2026-10-29 held-out run (10 items) did not separate `clef-flash` from
  `nimble`. Grow the held-out set, check how often the gate would have dropped a
  real command in the listener's own logs, then turn it on in the live config.
  2026-12-23: `message-routing` now has 30 held-out items. **Requires human:** run the decision models on it on an
  idle GPU, check the listener's own logs (private mail) for commands the gate would have dropped, and turn it on in
  the live config.

- [ ] [manual:2026-10-21] **Roadmap phase 4: 2 x RTX 3090 NVLink plan.** Before
  purchase, benchmark 70B-class 4-bit models on rented dual-GPU capacity;
  after install, compare vLLM/ExLlama tensor parallelism with llama.cpp
  splitting and measure the NVLink benefit.
  **Requires human:** rent dual-GPU capacity and decide on the purchase.

- [ ] **vLLM inference backend** `[manual:2026-06-17]` — evaluate replacing Ollama with vLLM for higher throughput via paged attention and continuous batching. RTX 3090 24GB is capable. Worth testing on qwen3:14b and qwen3:32b. Primary benefit is concurrent request handling; for serialized personal-assistant use Ollama is sufficient. Benchmark: tokens/sec and TTFT vs Ollama at Q4_K_M. Reference: vllm-project/vllm, `vllm serve <model> --quantization awq`.
  **Requires human:** approve pulling the vLLM image and model weights, and give it idle GPU time.

- [ ] [manual:2026-12-23] **Re-run the coding sweep with the paged read and search tools.** Same model, tasks and
  timeout as the 2026-11-11 run, so the tool set is the only change; `max_iterations=12` is the next suspect.
  **Requires human:** run it on an idle GPU.

## In Progress

## Done

- [x] [manual:2026-11-15] **Candidates not yet investigated for K3s:** the Stratum proxy (see bit-byte-block's backlog)
  and the daily career job (see career's). Everything else reviewed stays on the host on purpose: it reads or controls
  the machine (hardware monitors, VPN, ingress, the SMB share), runs AI agents with repository write access, needs
  host-labelled folders (the intake report's receipts), or measures the host itself (the network snapshot).
  Done 2026-12-23: both investigations are now pending items in the repositories that own them (bit-byte-block: the
  Stratum proxy; career: the daily job), so they are tracked there.
- [x] [manual:2026-10-31] **Archive the result store as zstd JSON Lines.** The store (`resultstore.py`) is SQLite,
  so a diff-friendly, compact text archive of its rows (Python 3.14 has `compression.zstd` in the standard
  library) would make a result set easy to commit, share and rebuild from. Add `store export` / `import`.
  Done 2026-12-23: `crew-chief store export` and `store import`; a round trip of the current `results/` (122 runs)
  was checked.
- [x] [manual:2026-11-01] **Wire the decision benchmark into the live timer and check its first run.** `storage
  decision-bench` is called from `scripts/run_benchmark.sh` but has only been dry-run; confirm the first Sunday run
  finishes inside the unit's 2 h limit with the ECU lease, and that `last_decisions` is written for each model.
  Done 2026-12-23: the 2026-12-20 scheduled run held an `ecu` batch lease, finished in 81 minutes (limit 2 h) and
  wrote results for all 12 suites. `last_decisions` was not being written: the policy names decision models without
  `:latest` and the storage state uses the full name, so the warm and cold cadence never applied either. Fixed; the
  next Sunday run writes it.
- [x] [manual:2026-10-31] **Per-item views and the private results folder for the result store.** Every public
  result kind is imported now (taskbench, routebench, test-bench, inference speed, engine matrix); the interface's
  private results folder is not. Add per-item views from `answers` (a confusion matrix, the items every model got
  wrong) and decide how private runs are named in the store without leaking them into the shared one.
  Done 2026-12-23: `/render/<run>/confusion.*` and `missed.*` show per-item answers; private results have their own
  store file, served at `/render/private/...` and listed with `?dir=private`.
- [x] [manual:2026-11-10] **Import OCR results into the result store and bench
  UI.** `ocr-bench-*.json` is intentionally standalone in v1. Add the result
  kind, per-case views, CER/WER/field measures, and a leased OCR job form after
  the report schema has survived a live Tesseract/Ollama run.
  Done 2026-12-23: `resultstore` imports `ocr-bench-*.json` (kind `ocrbench`),
  `/render/<run>/cases.{html,csv,md,json}` gives CER, WER and field accuracy per case, the results list and profile
  scoring include OCR reports, and the New run form starts an OCR job (an exclusive `ecu` lease when a runner is
  `ollama:`). Checked with synthetic reports; no live job was started.
- [x] [manual:2026-11-10] **Diagnose the coding failures from the saved results, then change something.**
  Two identical 300 s runs of `qwen3.5:27b` gave 2/9 and 0/9, so a third identical run would
  only add noise. Read the saved patches and tool traces for the trials that never edited
  (service reply loop guard, Signal and Gmail one-time-code) and the invalid edit attempts
  (Archility shell tokens), and form a hypothesis. Run the next sweep only for a new model, a
  new task, or a changed parameter (prompt, tool set, `max_iterations`, context size,
  temperature), and use `--resume` and the review cache.
  Done 2026-12-23: read the saved traces of both 300 s runs. `read_file` returned only the first 12000 characters
  with no way to page or search, so most of `listener.py` (42 000 characters) was invisible; the service-reply,
  Signal and Gmail trials never edited and said the file was truncated. The invalid edits there follow from the same
  limit, and several runs also used up `max_iterations=12`. The benchmark agent now pages `read_file` and has
  `search`; reports record the tool set and `--resume` refuses to mix them.
- [x] [manual:2026-12-23] **Upload build artifacts from CI.** The `build` job keeps the wheel and sdist for 14 days.
- [x] [manual:2026-12-23] **Run CI jobs only when relevant files change.** Jobs are skipped when a change cannot affect them (rules in `ci.yml`).
