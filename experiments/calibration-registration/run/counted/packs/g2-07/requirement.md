# Directory creation fails on deeply nested paths

Resolving a directory with `ensure_exists=True` or placing a file can raise
`RecursionError` when many parent directories are missing. Both operations
should work for any nesting depth the filesystem supports, regardless of
how much of the path already exists.

Keep the usual path selection and creation rules for user and site locations.
Create each missing directory with the permissions appropriate to that location,
leave existing directories unchanged, and report filesystem errors if a
required directory cannot be created. Placing a file should return its path
without creating the file. Lookups that don't request creation should remain
read-only.
