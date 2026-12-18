---
name: run-eval
description: Run an evaluation suite specified by the user, compare timestamped results with a previous run, and help diagnose and refine cases or parameters.
---

# Run and review evals

Use the suite, runner, parameters, case files, and output location supplied in the user's request. Inspect the relevant files to learn the runner's arguments, result format, scoring rules, and whether it makes live or paid calls. Ask for missing information only when it cannot be inferred from the project.

1. Save each run to a distinct file named with the suite name and a UTC timestamp (`YYYYMMDDTHHMMSSZ`). Use the user's output directory, or the suite's existing results directory. Check whether timestamped outputs there are ignored by Git; add a narrow ignore rule if needed. Never overwrite an earlier report. If the runner cannot choose an output path, preserve its output under a timestamped name after the run.
2. Run the requested suite with the supplied parameters. Record the command, report path, and exit status. Inspect the report even if the command fails; distinguish evaluation failures from runner or service errors.
3. Select the most recent comparable earlier report unless the user names one. Parse reports programmatically when possible. Compare suite-level metrics and individual cases using stable case IDs or the suite's equivalent identity, never array position alone. Use the suite's own pass/fail criteria. Report current failures, recovered cases, new failures, and changed outputs; note added, removed, or relabeled cases separately.
4. Explain metric changes with their denominators and any available usage, cost, or latency figures. Record changes to model, prompt, dataset, grader, or other run parameters that could affect comparability. If there is no comparable prior report, give the current result without implying improvement or regression.
5. Work with the user to diagnose failures and choose a focused change. With the user's examples or direction, update the specified cases, prompts, graders, runner settings, or other eval parameters. Preserve the suite's schema and anonymize production data before storing it. Run again into a new timestamped report when asked to test the change.

Summarize findings for the user instead of asking them to read raw output. Keep the conclusion limited to the cases and metrics actually evaluated.

For live model evals, run with network access outside the sandbox when sandbox restrictions block outbound connections. Preserve the failed report and use a new timestamped output for the retry.
