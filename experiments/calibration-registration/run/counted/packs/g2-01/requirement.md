# Report dependency group cycles consistently

A dependency group can appear to be two different groups in a cycle error when its name is spelled differently in an include.

When resolving dependency groups, use the same group identities for cycle diagnostics as for lookup. Names are lowercase with each run of hyphens, underscores and periods replaced by one hyphen. A CyclicDependencyGroup should identify the requested, including and included groups by these names in its attributes and message.

Keep the existing diagnostic formats. A group that includes itself should be reported as such, and a cycle between distinct groups should show the two arrows. Preserve the current error grouping, lookup results and resolution of valid requirements.
