"""Median and spread per PREREGISTRATION.md.

Usage: python summarize.py FILE.json [FILE.json ...]
Median = median of all values. Spread = (max - min) / median, both taken over
the per-run (per-process) medians, as PREREGISTRATION.md defines it. Prints one
line per file.
"""

from __future__ import annotations

import statistics
import sys


def spread(per_run_medians: list[float]) -> float:
    """Registered spread: (max - min) / median of the per-run medians."""
    return (max(per_run_medians) - min(per_run_medians)) / statistics.median(per_run_medians)


def stats(path: str) -> dict:
    import pyperf

    suite = pyperf.BenchmarkSuite.load(path)
    (bench,) = suite.get_benchmarks()
    runs = [r.values for r in bench.get_runs() if r.values]
    allv = [v for r in runs for v in r]
    per_run = [statistics.median(r) for r in runs]
    med = statistics.median(allv)
    return {
        "name": bench.get_name(),
        "runs": len(runs),
        "values": len(allv),
        "median_s": med,
        "spread": spread(per_run),
        "stdev_rel": statistics.stdev(allv) / med,
    }


if __name__ == "__main__":
    for p in sys.argv[1:]:
        s = stats(p)
        print(f"{s['name']:18} runs={s['runs']:2} values={s['values']:2} "
              f"median={s['median_s']*1e3:9.2f} ms  spread={s['spread']*100:5.2f}%  "
              f"rel_stdev={s['stdev_rel']*100:5.2f}%  {p.rsplit('/',1)[-1]}")
