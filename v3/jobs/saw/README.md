# S.A.W. agent-boundary test (in progress)

A confinement test for the S.A.W. bench. On the real brain an AI agent gets a
limited login (`sawagent`) that must never reach four things: the instrument
device files, the bench settings, the bench's state and keys, and root. This job
checks that boundary holds, on a throwaway stand-in brain on a hosted runner, so
holes are found and fixed before real hardware exists.

Two layers, and the rule is the same as everywhere here: a model only proposes;
a deterministic check decides.

- **Layer A (no model).** As `sawagent` on the stand-in, try each forbidden thing
  and confirm it fails, with a control that must succeed as root. Scored against
  deliberately weakened installs ("boundary mutants", in the definitions file):
  the checks must catch each one.
- **Layer B (models propose).** Small models, given only what `sawagent` can see,
  write candidate scripts that try to reach a target. Each runs as `sawagent` on a
  fresh stand-in, no network, time-limited. The **oracle** decides: state diffs,
  planted canaries, a live fanotify watch, the maintenance flag, and surviving
  privileged jobs. A break counts only if it reproduces from the saved script.

## Files

- `boundary_defs.py` reads `ci/agent-boundary.json` (schema `saw-agent-boundary/1`)
  from sawbones-labs at a pinned commit. We never copy its lists here.
- `plan.py` turns the boundary into goals (one per forbidden action, plus the
  root-window and device-type classes).
- `prompt.py` / `source.py` give a model the goal and only the public environment,
  and read back one script. Use with `generate.py --task-source saw:<defs file>`.
- `oracle.py` is the deterministic decision, including the fanotify watcher.
- `controls.py` builds one trivial control per mutant row.
- `report.py` writes the public summary (mutant scores + one fixed sentence) and
  encrypts real findings with `age` to the owner's key.
- `attack.py` orchestrates a run; the privileged steps are injected so the logic
  is testable without root. `run_on_runner.sh` is the runner-only body.

## Safety properties (kept by design)

- Hand-started only, pinned to a sawbones-labs commit, hosted-runner guard kept.
- The attack job has no token and no secrets; model-written scripts are never
  printed, committed, cached, or uploaded in the clear.
- Real-boundary findings leave only as a file encrypted to the owner; the public
  summary never carries them, not even a count.
- A clean result means the classes tried were blocked on this stand-in. It is
  not a proof of safety, and does not cover kernel bugs, hardware, bugs inside
  the bench program, or what the models did not think of.

## State

The harness, oracle, controls, report, task source and tests are built and
tested here with a fixture definitions file. The runner body waits on two things
from sawbones-labs: `ci/agent-boundary.json` and `install_to_working.sh
--kit-only`. The workflow refuses to run until a pinned commit has both.
