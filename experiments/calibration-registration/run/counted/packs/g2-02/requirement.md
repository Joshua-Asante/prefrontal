# Detect drift when vendor exports change names

A fresh export can leave a directory full of CSVs with none of the names in its SHA256SUMS. The manifest check currently treats that directory as an absent dataset and succeeds.

In default and explicit check mode, assess each manifest directory independently under the existing CSV selection and hashing rules. For a valid manifest with entries and no applicable CSVs, keep the `WARN absent-tree skip` warning and continue without failing that directory. Otherwise report every extra, missing or mismatched file on stderr with its usual diagnostic and repository-relative path. A valid empty manifest describes zero files.

Return 1 if any directory has drift or a manifest error and 0 otherwise. Preserve the existing manifest ownership, listing and regeneration behavior, including dry runs.
