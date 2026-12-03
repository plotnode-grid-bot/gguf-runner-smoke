
## S.A.W. agent-boundary test

Hand-started only, and only when `sawbones-labs` has no queue (both repos share the account job limit). Start it from Actions, "saw boundary", with the sawbones-labs commit to pin (must have `ci/agent-boundary.json` and `--kit-only`), the mode (`mutants` to score Layer A against the weakened installs, `real` to probe the real boundary), optional Layer B models, and in `real` mode an `age` recipient for the encrypted findings. One run at a time. See `v3/jobs/saw/README.md`.
