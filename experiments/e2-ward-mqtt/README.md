# E2 — availability and access control on the ward MQTT broker

**Plane B.** Bedside monitors publish vital signs over MQTT to a Mosquitto
broker; a ward collector subscribes. E2 asks what the broker-side controls cost
when the ward is calm, and what they achieve when it is not.

![E2 topology on GNS3](../../figures/topology-e2-gns3.png)

## The sub-experiments

| | Attack | Mitigation | The question |
|---|---|---|---|
| **E2a** | Connection exhaustion — many MQTT connections opened and held | Broker connection cap **+** nftables per-source rate limit | Do legitimate patients keep getting through while the connection table is under pressure, and what does the cap cost? |
| **E2b** | Malformed frames, and publishing to an unauthorised topic | Mutual TLS **+** per-topic ACL | Are forged and unauthorised publishes refused, *and where* — at the TLS layer or at the MQTT parser — and what does TLS cost? |
| **E2c** | — (cost only, across the scale matrix) | The combined hardened posture: cap, mutual TLS and ACL together | What does the whole hardened configuration cost, and does the cost scale with the ward? |
| **E2d** | Connection exhaustion, started **10 s before** the patients | Per-source rate limit alone | What does the rate limit actually recover, when delivery has room to fall? |

### Why E2d exists

E2a–E2c cannot measure efficacy on delivery. The patients connect before the
flood starts and hold their connections, so delivery stays at 1.00 whether the
defence is on or off, and the efficacy test has no variance to work with. The
mitigation looked effective only because nothing was ever lost for it to save.

E2d starts the flood ten seconds ahead of the patients, so the connection table
is already full when they arrive. Delivery can now fall, and it does: **0.00 →
0.63** with the rate limit (*p* = 2.43 × 10⁻⁵) at 60 patients. The connection
cap is present in both attack conditions, so the comparison isolates the rate
limit alone.

Recovery is **partial, not total**. A per-source rate limit slows how fast one
source may open new connections; it does not evict a flood that is already
seated, so a persistent attacker keeps part of the table. That is the honest
result and it is reported as such.

## What is measured

- **Delivery ratio (PDR)** — messages received by the collector over messages
  published, matched by publisher id and sequence number.
- **End-to-end latency** — publish timestamp to receive timestamp, median and
  bootstrap 95 % CI.
- **Broker CPU and resident memory**, sampled by PID — the cost side.
- **Attack outcome** — connections established against refused; for E2b,
  whether each attempt reached the MQTT parser or was stopped at TLS.

## Running it

```bash
# GNS3, on the GNS3 VM (10 patients, 10 reps)
cd ~/testbed && bash sweep_gns3.sh 10 60 e2a e2b
python3 scripts/plane-b/analyze_gns3.py e2

# loopback (10/30/60 patients, 10 reps) — retired, but covers E2c and E2d
cd scripts/plane-b
bash sweep.sh 10 60
bash e2d_early.sh 10 60 60 10
python3 analyze.py
```

## Code and configuration

| | |
|---|---|
| Attacks | [`attack_conn_exhaust.py`](../../scripts/plane-b/src/attack_conn_exhaust.py), [`attack_malformed.py`](../../scripts/plane-b/src/attack_malformed.py) |
| Mitigations | [`ratelimit.sh`](../../scripts/plane-b/src/ratelimit.sh), [`e2a_mitig.conf`](../../scripts/plane-b/mosquitto/e2a_mitig.conf), [`e2b_mitig.conf`](../../scripts/plane-b/mosquitto/e2b_mitig.conf), [`hardened.conf`](../../scripts/plane-b/mosquitto/hardened.conf), [`acl`](../../scripts/plane-b/mosquitto/acl) |
| Baseline | [`baseline.conf`](../../scripts/plane-b/mosquitto/baseline.conf) |
| Components | [`patient.py`](../../scripts/plane-b/src/patient.py), [`collector.py`](../../scripts/plane-b/src/collector.py), [`monitor.py`](../../scripts/plane-b/src/monitor.py) |
| Orchestration | [`run.py`](../../scripts/plane-b/run.py), [`run_gns3.py`](../../scripts/plane-b/run_gns3.py), [`sweep.sh`](../../scripts/plane-b/sweep.sh), [`sweep_gns3.sh`](../../scripts/plane-b/sweep_gns3.sh), [`e2c_matrix.sh`](../../scripts/plane-b/e2c_matrix.sh), [`e2d_early.sh`](../../scripts/plane-b/e2d_early.sh) |
| Analysis | [`analyze.py`](../../scripts/plane-b/analyze.py), [`analyze_gns3.py`](../../scripts/plane-b/analyze_gns3.py) |
| Topology | [`gns3_build_e2.py`](../../scripts/plane-b/gns3_build_e2.py) — one switched segment, `10.0.0.0/24`: broker `.10`, collector `.20`, attacker `.100`, patients `.101`–`.110` |

## Results

| | |
|---|---|
| GNS3 | [`results/gns3/e2_summary_clock_corrected.csv`](../../results/gns3/e2_summary_clock_corrected.csv) · figures [`e2a`](../../figures/gns3/e2a_summary.png), [`e2b`](../../figures/gns3/e2b_summary.png) |
| Loopback | [`results/loopback/e2_summary.csv`](../../results/loopback/e2_summary.csv) · figures [`e2a`](../../figures/loopback/e2a_summary.png), [`e2b`](../../figures/loopback/e2b_summary.png), [`e2c`](../../figures/loopback/e2c_summary.png), [`e2d`](../../figures/loopback/e2d_summary.png) |
| Raw data | [`data/raw-gns3-e2.tar.gz`](../../data/), [`data/raw-loopback-e2.tar.gz`](../../data/) |
| Write-up | [`docs/e2-implementation-report.md`](../../docs/e2-implementation-report.md), [`docs/e2-progress-fixes.md`](../../docs/e2-progress-fixes.md) |

Headline numbers are in the top-level [README](../../README.md#results).

## Known gaps

- **E2c and E2d have not been re-run on GNS3.** The GNS3 figures cover E2a and
  E2b only. E2d is the experiment that carries the efficacy result, so re-running
  it there is the first item of future work.
- **GNS3 runs at 10 patients only.** The 10/30/60 scaling curve comes from the
  loopback harness.
- **Mutual TLS costs are not comparable across the two environments.** Debian's
  Mosquitto 2.0.11 on the GNS3 VM negotiates TLS 1.3 even when configured for
  1.2; the loopback broker used TLS 1.2.
