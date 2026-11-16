# T2: refuse symbolic-link state files

drafted by Codex; operator approval pending

The order state must be a regular file wherever the gate inspects it: committed states, intermediate pull-request commits, and the staged index. Refuse a symbolic link even when its stored target text parses as valid state JSON or the working copy appears regular. The working-state reader must also refuse a symbolic link, whether dangling or pointing to a valid state document. Preserve normal processing of regular state files.
