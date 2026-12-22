# ScopeGuard 1.0.0

ScopeGuard selects pytest cases from committed changes and explains each
decision. This release adds a pull request report, independent package
installation checks and a reproducible comparison of selection strategies.
It fixes a crash when merging fixture flags from cached analyses.

## Measured results

[Benchmark run 51061509681](https://github.com/zakariaabou/ScopeGuard/actions/runs/51061509681)
used Linux, Python 3.12.16 and pytest 9.2.0. Values below are medians across
three runs per strategy on a synthetic repository. Each test simulated 55 ms
of I/O. Total time includes analysis and excludes initial baseline creation.

| Change | Strategy | Tests | Reduction | Analysis (ms) | Total (ms) | Speedup | Failures found |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Passing | Full | 12 | 0% | 0 | 840.2 | 1.00× | N/A |
| Passing | Static | 1 | 91.7% | 210.2 | 435.4 | 1.93× | N/A |
| Passing | Coverage | 2 | 83.3% | 192.8 | 476.9 | 1.76× | N/A |
| Passing | Hybrid | 2 | 83.3% | 240.3 | 524.0 | 1.60× | N/A |
| Regression | Full | 12 | 0% | 0 | 857.1 | 1.00× | 2/2 |
| Regression | Static | 1 | 91.7% | 210.3 | 450.9 | 1.90× | 1/2 |
| Regression | Coverage | 2 | 83.3% | 192.6 | 495.5 | 1.73× | 2/2 |
| Regression | Hybrid | 2 | 83.3% | 238.7 | 536.6 | 1.60× | 2/2 |

Static analysis missed `test_shop.py::test_indirect`, which uses getattr.
Coverage alone matched hybrid recall with lower overhead on this example.
Passing runs had no failures to measure. Results do not establish recall on
other projects. Keep full-suite verification enabled.

## Installation and distribution

Use the wheel or source archive from the scopeguard-distributions CI artifact.
The [scopeguard name on PyPI](https://pypi.org/project/scopeguard/) is occupied.
Use a dedicated environment and an explicit file path. Public distribution
requires choosing a distinct distribution name and updating package metadata.
See the [quickstart](../README.md) and [operating guide](architecture.md).
