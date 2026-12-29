# Repeated current-directory prefixes prevent anchored matches

Paths such as `././build/output.txt` can miss a pattern like `/build/` even though
they name the same file as `build/output.txt`.

`normalize_file` should return a relative path with the leading slash removed
and no leading `./` components, however many there are. It should continue to
convert default or caller-supplied separators to `/` and preserve the spelling
of the remaining path.

For both `PathSpec` and `GitIgnoreSpec`, `match_file` and `match_files` should
match these paths as they would their normalized forms. `match_files` should
continue to yield the original inputs.
