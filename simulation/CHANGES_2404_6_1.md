# Release 2404.6.1

Maintenance release. No change to models, design or analysis results.

- runner.py: moving a validated run folder from `pending` to `runs` (or `rejected`) now retries when Windows briefly locks the folder (antivirus, search indexer, Explorer). After about a minute it falls back to copy, verify and remove. Previously the batch stopped with `PermissionError: [WinError 5]`.
- pmlab.py: BPMN export is skipped when Graphviz (`dot`) is not installed, instead of stopping the process mining stage. PNG and BPMN files are written when Graphviz is on the PATH.
