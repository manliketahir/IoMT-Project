# results — aggregated results

Everything the analysers derive from the raw sweep data in
[`../data/`](../data/). These are the numbers quoted in the
[README](../README.md) and in
[docs/implementation-report.md](../docs/implementation-report.md).

Statistics throughout: medians over 10 repetitions, bootstrap 95 % confidence
intervals, Mann–Whitney *U* for the cost and efficacy comparisons. One
implementation ([`../scripts/plane-b/analyze.py`](../scripts/plane-b/analyze.py))
produces all of them, so figures from the two planes are comparable.

## `gns3/` — the current results

One Docker container per role on an emulated Ethernet network, 10 patients,
10 repetitions per condition. All 160 runs (80 for E2, 80 for E6) passed the
sweep's validity checks.

| File | What it is |
|---|---|
| `e2_summary.csv` | E2a and E2b, as measured on the GNS3 VM's clock |
| `e2_summary_clock_corrected.csv` | The same, plus `*_real` latency columns divided by the measured clock factor |
| `e2_comparison_with_loopback.csv` | GNS3 against loopback at the same scale |
| `e2_clock_rate.txt` | The clock factor for the E2 sweep and its stability |
| `e2_analysis_stdout.txt` | The analyser's full output, including every *p*-value |
| `sweep_e2.log` | The sweep driver's log: every cell, retry and validity rejection |
| `e6_*` | The same six files for E6a and E6b |

**Read the clock-corrected file for latencies.** The VMware GNS3 VM's virtual
clock runs at a measured, steady 0.900 of real time on the development host, so
the as-measured latencies read about 10 % low. Counts, delivery ratios, attack
outcomes, CPU percentages and *p*-values are unaffected. The correction and the
evidence for it are described in [../docs/gns3-guide.md](../docs/gns3-guide.md).

## `loopback/` — the earlier-stage results

The single-host harness over the loopback interface. It is **retired**, but its
results are kept because they cover scales and sub-experiments that have not
been re-run on GNS3: E2 at 10, 30 and 60 patients, E2c and E2d at all, and E6 at
30 patients.

| File | What it is |
|---|---|
| `e2_summary.csv` | E2a–E2d across 10, 30 and 60 patients |
| `e2_summary_final.csv` | The same after the E2a cap-only correction described in [../docs/e2-progress-fixes.md](../docs/e2-progress-fixes.md) |
| `e2d_run.log` | The early-flood run's log |
| `e6_summary.csv` | E6a and E6b at 30 patients. The complete record for that sweep — its raw per-run data was not preserved; see [../data/README.md](../data/README.md) |
| `sweep_e6.log` | The E6 sweep driver's log |
| `bc_summary.csv` | The ward → clinical boundary run. **Preliminary: 3 repetitions, not 10.** The confidence intervals overlap, so it supports no claim in either direction |
| `noconnect/` | A diagnostic: the attack stimulus opening TCP connections without completing MQTT CONNECT, against the baseline and hardened postures |
| `distributed/` | A diagnostic: the same connection flood spread across 1 and 8 source addresses, to check that the per-source rate limit keys on the source |

## Column conventions

| Column | Meaning |
|---|---|
| `exp`, `condition`, `scale`, `reps` | the cell: sub-experiment, one of the four conditions, patients, repetitions |
| `pdr_med`, `pdr_lo`, `pdr_hi` | delivery ratio: median and bootstrap 95 % CI |
| `lat_ms_*`, `ack_ms_*` | end-to-end latency (E2) or HL7 ACK latency (E6), ms |
| `*_real` | the same divided by the measured clock factor — GNS3 files only |
| `cpu_med`, `rss_kb_med` | the target process's CPU % and resident set, sampled by PID |
| `forged_accept_med`, `forged_persist_med` | E6a: the share of forged results accepted, and the count persisted |
| `atk_established_med` | connections the attack stimulus established |
| `attack` | a free-text record of what the attack achieved in that cell |

An empty cell or `nan` is not missing data. It means the metric does not apply
to that condition — no attack ran, so there is no attack outcome; or nothing was
delivered, so there is no latency to report. The E6b `attack` row is the second
kind: delivery is 0.00 and the ACK latency is therefore blank.
