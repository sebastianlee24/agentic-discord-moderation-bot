# Validation Guide

After implementation, run only the timeout-tool unit tests in the existing test module (select their actual names when implemented):

```powershell
.venv/Scripts/python.exe -m pytest -q tests/unit/test_moderation_tools.py -k timeout
```

With the existing model credentials configured, run the extended Spec 006 evaluation against simulated Discord actions:

```powershell
$stamp = [DateTime]::UtcNow.ToString('yyyyMMddTHHmmssZ')
.venv/Scripts/python.exe -m scripts.eval_moderation_006 --cases evals/moderation_006.json --output "evals/results/moderation_006_$stamp.json"
```

Review low-severity cases for deletion and warning with no timeout; higher-severity cases for all three actions, permitted durations and relevant reasons; clean cases for no action. Inspect failures, timeout ordering, and warning quality; compare verdict/severity results with earlier reports where available. The evaluation uses a model but must not call Discord.

## Baseline review (2026-12-23)

The network-enabled run `evals/results/moderation_006_20261223T181738Z.json` (exit 0) is saved as `evals/results/moderation_006_baseline.json`. Verdicts matched 35/36 cases; h13 was a false negative. Timeout presence matched 28/36: 12/20 expected higher-severity timeouts occurred, 11/11 lower-severity cases had none, and 5/5 clean cases had no action. All 12 actual durations were permitted. Only 2/10 higher-severity comparison pairs had timeouts on both sides; both were ordered as expected. All three simulated individual action failures left the other two attempted. Manual review found all 30 delivered warnings and all 12 timeout reasons identified the concern. The run used 57,406 reported tokens; it did not exercise real Discord. A sandboxed attempt first produced 36 connection errors in `evals/results/moderation_006_20261223T181629Z.json` (exit 1).

The earlier verdict-only report had 24/24 correct on its 24 cases; all 24 shared verdicts remained unchanged. The new run added 12 cases and action scoring, so aggregate results are not directly comparable. Both used `gpt-6-luna` and the same verdict prompt.
