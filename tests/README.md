# Test layout

Start with application availability, capability honesty and real SolidWorks document smoke tests. Parametric tests must assert rebuild/error state, not just API return values.

Coverage is gated at 70% in CI (`pytest --cov=cdt_solidworks --cov-fail-under=70`, Linux job). On the shared `/mnt` mount, coverage's SQLite data file can hit a lock error; set `COVERAGE_FILE` to a local path (e.g. `COVERAGE_FILE=/tmp/cov/.coverage`) when running with `--cov` on 227.
