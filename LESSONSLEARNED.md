# LESSONSLEARNED.md

Tracked durable lessons for `crew-chief`.
Unlike `CHATHISTORY.md`, this file should keep only reusable lessons that should change how future sessions work in this repo.

## How To Use

- Read this file after `AGENTS.md` and before `CHATHISTORY.md` when resuming work.
- Add lessons that generalize beyond a single session.
- Keep entries concise and action-oriented.
- Do not use this file for transient status updates or full session logs.

## Lessons

- **Benchmark benchmark-site settings, never benchmark-job launch.** A repeated latency probe must
  not consume GPU time or invoke models. Exercise the canonical atomic profile store with one
  bounded synthetic profile, hide that reserved namespace from the UI and job lookup, and require
  loopback plus the explicit Tachometer header.
- **An aggregate score needs gates, ties and a sensitivity sweep.** A weighted
  sum of accuracy and speed lets a fast, inaccurate model win and turns a
  one-item difference into a rank. Gate unacceptable accuracy and tail latency
  first, call scores within a tie margin equal, and show who leads at other
  weights. On 2026-10-30 `clef-flash` and `tev1` swapped the lead at an accuracy
  weight near 0.78, so the honest `interactive` result was a three-way tie.

- **Normalise speed against the field as well as against a fixed target.** An absolute
  latency curve scores every model under its target as 1.0, so a fast field looks
  tied; a curve relative to the fastest and slowest performer separates them but
  means nothing across runs. Blend both with one weight, leave rule baselines
  (0 ms) out of the range, and keep gates absolute so the least-bad model cannot pass.
- **Style web surfaces with the system theme tokens, never literal colours.** traction-control
  owns the themes (`themes/themes.toml`, `docs/system-theme.md`); a page inlines the vendored
  `src/crew_chief/theme/portfolio-theme.{css,js}` and writes `var(--surface)`. A literal colour
  silently ignores the theme switcher. `tests/test_theme.py` fails on a literal colour in the
  generators and on a vendored copy that drifted from the source.
- **Test a proxied service with the proxy's Host header, through the CLI entry point.**
  The server unit tests built the server directly and passed while the CLI never
  forwarded the allowed hostname, so the live service answered 403 behind Caddy. When
  scripting a patch, assert the old text is present: a formatter rewrap made one
  replacement a silent no-op.
- **A benchmark UI that starts jobs must build the command itself.** Accept suite
  names and runner specs of a fixed shape, pass an argument list (never a shell),
  bind to loopback, check Host and Origin, run one job at a time on a shared GPU,
  and kill the running job when the server stops.
- **Score a model selector on total latency against the best single model.** A
  router's cost is its own call plus the chosen model's call, so accuracy alone
  hides the loss. Compare it with always using each candidate, a free lookup of
  the best dev-accuracy model, and a confidence cascade, and keep the oracle (the
  fastest correct candidate) off the Pareto front because it cannot be deployed.
  On 2026-10-30 `clef-flash` routing among four System One models matched asking
  `clef-flash` directly on accuracy at 3.3 times the latency, and chose the
  fastest correct model for 3 of 88 items.

- **Show the allowed answers before the input in decision prompts.** With the
  item first and the categories after it, `qwen2.5-coder:7b` scored 0.45 on the
  Clockwork watch suite; with the question and every allowed value first it
  scored 0.80. A low score first suggested missing model knowledge; it was
  prompt order. Check the prompt and read the confusion matrix before blaming
  the model.

- **Grow a decision benchmark by freezing its train split and baseline.** Add
  new examples only to the held-out test split and do not teach the keyword
  rules their vocabulary. Otherwise the expansion tunes the benchmark to its
  answers instead of measuring generalization on more cases.

- **An OCR benchmark must start from pixels.** Receipt category and schema
  extraction suites receive text after recognition, so they cannot measure
  character loss, digit substitutions, reading order, rotation, blur, or
  multilingual glyphs. Score transcription with CER/WER, score reviewed
  business fields separately, and keep engine errors separate from bad output.
  Synthetic images are a safe repeatable baseline, not a substitute for an
  ignored, consented, redacted real-scan calibration set.

- **Historical test replay needs three independent checks.** Run the old suite
  on the before commit (green), apply only selected tests from the after commit
  to old source (red), and run the same suite at the after commit (green).
  Withhold the reference source fix from the agent, stage injected tests before
  scoring edits, and reject any agent change to tests or unapproved paths.
  Report tool-use failures, agent errors, and timeouts separately from a
  completed code edit that leaves tests failing.

- **A historical-replay task may claim only what its selected tests enforce.** A
  reference commit can contain a broader integration fix than its regression
  test. Name and prompt the benchmark around the observable assertions; do not
  score an untested call site by implication from the reference diff.

- **Probe each installed model tag for structured tool calls before a coding
  sweep.** Use the same Ollama provider and a tiny tool schema, then check the
  returned tool name and argument shape. Installed tags can return HTTP 400
  for tool calling or a call with unusable arguments even when text inference
  works. Record that capability separately from repair outcomes. For the
  historical suite, prefer cases where later tests fail by assertion on old
  source; import or collection errors are less precise behavioral evidence.

- **Check authenticated HTML delivery after updating reports served by Caddy.**
  The benchmark site needs `httpd_sys_content_t` on report files. Copying HTML
  from `/tmp` with `cp -a` kept `user_tmp_t`, causing direct report URLs to
  return 403 and the symlink index to fall back to directory browsing. Generate
  in `results/` or run `restorecon` after staging, then verify the root and
  latest report return HTTP 200 with `Content-Type: text/html`.

- **Static benchmark links need a stable target and generator support.** The
  benchmark site serves `results/` with `latest.html` as its index. When adding
  another report type, link it from both report generators and update a stable
  `*-latest.html` symlink after each run. Reports in `results/` are available to
  everyone with site access, so write sensitive trials elsewhere with `--out`.

- **Test-outcome benchmarks need a failing baseline in a disposable checkout.**
  Keep the task patch and test command fixed across models. Verify that the
  seeded failure is a completed test failure before starting an agent; score
  the final suite and allowed file changes, not the model's written claim.
  For this repo's local benchmark, expose only read, exact replacement, and
  fixed test tools to the model, and keep JSON/HTML reports gitignored.

- **CUDA GPU passthrough in rootless Podman requires six categories of host resources**: (1) device nodes (`/dev/nvidia0`, `/dev/nvidiactl`, `/dev/nvidia-uvm`, `/dev/nvidia-uvm-tools`, `/dev/nvidia-modeset`, `/dev/nvidia-caps/*`), (2) `--security-opt label=disable` for SELinux Enforcing hosts, (3) `--security-opt seccomp=unconfined` so CUDA ioctl syscalls are not blocked, (4) the driver API lib (`libcuda.so.1`), (5) the management lib (`libnvidia-ml.so.1`), and (6) the three CUDA runtime JIT/compiler libs that `libcuda.so.1` dlopen()s: `libnvidia-ptxjitcompiler.so.1`, `libnvidia-nvvm.so.4`, and `libnvidia-gpucomp.so.<version>`. Without categories 3 or 6 the GPU is detected and VRAM allocation succeeds but the first compute kernel crashes with "CUDA error: unknown error / exit status 2". Always resolve symlinks to the real versioned files before mounting (use `readlink -f`) to avoid dangling soname links inside the container.
- **`libnvidia-gpucomp.so` has a version-specific soname** (e.g. `libnvidia-gpucomp.so.580.142`) with no `.so.1` alias, so it must be mounted under its full versioned basename; use a glob over the host lib dir to stay driver-version-agnostic.

- Document the repository around its real execution, curation, or integration flow instead of only the top-level folder list.
- Keep local-only, private, reference-only, or generated boundaries explicit so published or runtime behavior is not confused with offline material or non-committable inputs.
- **Always run `pre-commit run --all-files && pytest -q` before every commit, without exception.** ruff-format and ruff lint auto-fix files on the first run (exit 1); re-run immediately after to confirm clean (exit 0), then stage the formatter's changes and commit. Skipping this is what causes CI failures. The check takes under 5 seconds and must not be omitted even for "docs-only" or "trivial" changes — formatting violations have appeared in `.py` files touched incidentally.
- Re-run repo-appropriate validation after changing generated artifacts, diagrams, workflows, or other CI-facing files so formatting and compatibility issues are caught before push.
- The Python client (`crew_chief.client`) is intentionally stdlib-only; keep it dependency-free so any portfolio repo can install it without pulling in extra transitive dependencies.
- Model weights live in the named Podman volume `crew-chief-models`, not in the container image itself; rebuilding the image does not lose pulled models.
- The `config/ollama/config.env` file contains host-specific Ollama env vars and must stay gitignored; commit only the `.example` template.
- **Example/template files are public — never put real values in them, even commented out.** `config/listener/config.toml.example` is tracked by git; KeePass entry paths, phone numbers, email addresses, file system paths, and any other instance-specific identifiers must use generic placeholders (e.g. `"your-keepass-entry-path"`). Real values belong only in the gitignored `config/listener/config.toml`. The same rule applies to `config/env.example` and any other `.example` file in this repo.
- **auto-pass KeePass entry paths are sensitive identifiers.** They reveal the structure of your password database and may expose account names or service identifiers. Treat them like passwords: store them only in gitignored local config files, never in committed example templates or documentation.
- **Local tool-capable models can emit plain-text pseudo tool-call JSON instead of real tool uses.** In `Agent.run`, treat content like `{"name": "greeting", "parameters": {...}}` as malformed function-call output for conversational prompts: retry once with an explicit correction, then fall back to plain text rather than showing raw JSON to the user.
- **Pseudo tool-call detection must ignore real schema/examples but still catch meta-preface leaks.** If a reply ends with a pseudo tool object such as `{"name": "shell", "parameters": {...}}` after reasoning text like "Since there's no explicit request...", treat it as malformed tool output. Do not do that when the user explicitly asked for a JSON/schema/example shape, or when the assistant clearly labels the object as an example.
- **Greeting-prefixed command requests are still command requests.** When classifying prompts in `Agent.run`, do not treat messages like `"hi, what's the uptime?"` as conversational for fallback handling; live system requests must stay on the shell-enforcement path even if they begin with a greeting.
- **CLI-backed providers must fence transcript-like user input as literal text.** `claude` / `codex` providers flatten structured history into a single prompt string, so a user message containing lines like `[System]`, `User:`, or `Assistant:` can be misread as active prompt structure. Detect that shape in `_messages_to_prompt()` and wrap it with an explicit "this is the user's message" preface instead of sending it raw.
- **pre-commit tool versions must exactly match CI versions.** Mismatches silently pass locally and fail in CI. The ruff v0.4.4 pre-commit pin lacked src-layout auto-detection and accepted a wrong import sort order that CI's v0.15.9 rejected. Keep `.pre-commit-config.yaml` rev values in sync with the versions pinned in `.github/workflows/ci.yml`.
- **intake pipeline emails must be excluded from crew-chief processing.** The receipt-intake pipeline sends notifications FROM and TO the same Gmail address with an `[intake]` subject prefix. crew-chief trusts that address, so it processed receipt notifications as user commands and replied — triggering a self-feeding loop. Add subject-prefix exclusion (e.g. `subject_exclude_patterns = ["[intake]*"]`) to `GmailConfig` so intake emails are dropped before any LLM or dispatch processing. This is a tracked backlog item.
- **Keep the Continue config keyless and model-accurate.** `~/.continue/config.yaml` is plain text and editor local history keeps copies of every save, so literal `apiKey:` values leak easily; reference keys as `${{ secrets.NAME }}` resolved from `~/.continue/.env` (mode 600) instead. List only models that are pulled and tool-capable, and do not leave a 3B model as the selection — it fabricates commands instead of calling tools.
- **Same-address self-email is architecturally ambiguous.** When an inbox receives mail from its own address, crew-chief cannot distinguish a legitimate user command from an intake notification or its own loop reply based on sender alone. The reply marker and auto-reply header guards stop crew-chief's own replies; subject-prefix or Gmail-label filtering is needed to stop third-party pipelines using the same address.
- **Do not re-run a benchmark whose model, task and parameters are unchanged.** An identical rerun costs GPU time (about 40 minutes for the coding sweep) and, for a stochastic agent, only adds a second noisy number: two identical 300 s runs scored 2/9 and 0/9 with different cases passing. Re-bench only for a new model, a new task, or a deliberately changed parameter, and record which one changed. Use `--resume` and the review cache so that even a justified run repeats nothing.
- **Check what a lease's contention report counts before distrusting a run.** `ecu` flagged the benchmark's own Ollama runner (`llama-server`) as 95% of the contention, which led to discarding a valid run. Trace the report with `ecu leases` (process names and times against the agent phase) and pass `--own-gpu-process` for the workload's own processes.

- A verification script must fail when it cannot run its probes. The K3s pilot's `verify.sh` printed
  `ok` for every "should be blocked" probe against a cluster with no pod, because a failed `kubectl
  exec` looked the same as a blocked connection. Report "closed" only when the probe ran and the
  connection was refused, and exit non-zero when there was nothing to probe. Give every verifier a test
  against a fake tool that does nothing.
- Binding a Kubernetes API server to loopback breaks the cluster: pods reach it at the node address
  through the `kubernetes` service. Keep it off the LAN with the firewall (and a guard that fails if a
  zone opens its port), not with `--bind-address`.

### 2026-11-15 — Reading back what is actually in effect after a hand-over

- A hand-over that reports success can leave the old thing running. Read the effective state afterwards (for a
  systemd unit, `systemctl --user show UNIT -p ExecStart`) instead of trusting that the step you ran took effect.
- When a pod's network policy drops traffic you expected to be allowed, read Hubble's verdict first ("denied by
  denylist" names the cause). On a single node, Cilium's `cluster` and `kube-apiserver` entities include the host.
- Run a deploy only on purpose. A deploy command that appears inside prose (a backlog entry, a doc) must never be
  executed by the shell that writes it: write such text with a file tool or a quoted heredoc.
- **A tool that truncates must say how to get the rest.** The repair benchmark cut every file at 12000
  characters, so models could not reach most of `listener.py` and three trials never edited. Read the saved
  traces before blaming the model or re-running.
- **Check that a scheduled run wrote its state, not only that it exited 0.** The weekly decision benchmark
  succeeded for weeks while `last_decisions` was never written, because the policy names a model without
  `:latest` and the storage state uses the full name. Match model names through `canonical()`.
