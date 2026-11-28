# Benchmarks

Held-out benchmarks have **not yet run**. The frozen protocol is in
[bench/PROTOCOL.md](bench/PROTOCOL.md). Results will be generated from a committed,
clean source tree and recorded here after actual execution.

The selected development demo is not a held-out result. It currently reproduces
a collision, removes redundant faults, replays its saved expectation and compares
the baseline with a freshness-aware controller. Fresh range bias remains a known
limitation of both controllers. No simulation result implies hardware safety.
