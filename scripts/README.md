# scripts — the harness

All the code, organised by the plane it belongs to. Each plane's directory is
self-contained and its internal layout is load-bearing: the orchestrators
resolve `mosquitto/`, `src/` and `certs/` relative to their own directory, and
the GNS3 deployment copies each plane directory into the VM whole. That is why
the configuration files live here rather than in a separate top-level
directory.

```
plane-b/    Ward plane — MQTT over Mosquitto (E2), and the B→C boundary
plane-c/    Clinical plane — HL7 v2 over MLLP (E6)
figures/    Figure generators; read the committed results, need no testbed
```

Plane C imports plane B's statistics (`analyze_e6.py` imports `analyze.py`), so
the two directories must stay siblings.

---

## Attack implementation scripts

Each generates the stimulus one experiment measures a defence against. They
target only this testbed's own broker and listener and default to the loopback
address; they take no target they were not given.

| Script | Experiment | What it does |
|---|---|---|
| [`plane-b/src/attack_conn_exhaust.py`](plane-b/src/attack_conn_exhaust.py) | E2a, E2d | Opens many MQTT connections and holds them, to fill the broker's connection table |
| [`plane-b/src/attack_malformed.py`](plane-b/src/attack_malformed.py) | E2b | Sends malformed MQTT frames, and publishes to a topic the client is not authorised for. Records, per attempt, whether the bytes reached the MQTT parser or were stopped at TLS |
| [`plane-b/src/attack_distributed.py`](plane-b/src/attack_distributed.py) | threat-model probe | Runs the connection flood from several distinct source addresses, to check that a per-source rate limit keys on the source rather than the aggregate |
| [`plane-c/src/attack_hl7_tamper.py`](plane-c/src/attack_hl7_tamper.py) | E6a | Forges a *physiologically plausible* vital sign for a real bed as a well-formed `ORU^R01` and sends it over MLLP. Plausible on purpose: validation is not the defence being credited |
| [`plane-c/src/attack_hl7_exhaust.py`](plane-c/src/attack_hl7_exhaust.py) | E6b | Opens many MLLP connections and holds them, to starve the listener's bounded global pool so the legitimate gateway cannot get a slot |

## Mitigation implementation scripts and configuration

| File | Experiment | The control |
|---|---|---|
| [`plane-b/src/ratelimit.sh`](plane-b/src/ratelimit.sh) | E2a, E2d | nftables per-source new-connection rate limit — the firewall half of the E2a mitigation, which Mosquitto cannot do itself |
| [`plane-b/mosquitto/e2a_mitig.conf`](plane-b/mosquitto/e2a_mitig.conf) | E2a, E2d | Broker-side connection cap — the broker half |
| [`plane-b/mosquitto/e2b_mitig.conf`](plane-b/mosquitto/e2b_mitig.conf) | E2b | Mutual TLS plus the per-topic ACL |
| [`plane-b/mosquitto/hardened.conf`](plane-b/mosquitto/hardened.conf) | E2c | The combined hardened posture: cap, mutual TLS and ACL together |
| [`plane-b/mosquitto/baseline.conf`](plane-b/mosquitto/baseline.conf) | all | The unmitigated broker — the `baseline` and `attack` conditions |
| [`plane-b/mosquitto/tls.conf`](plane-b/mosquitto/tls.conf) | — | TLS settings shared by the hardened configurations |
| [`plane-b/mosquitto/acl`](plane-b/mosquitto/acl) | E2b, E2c | The per-topic access control list: a bed may publish only its own topic |
| [`plane-c/src/hl7_allowlist.sh`](plane-c/src/hl7_allowlist.sh) | E6a | nftables allow-list: a peer that is not the gateway never completes a TCP connection to the MLLP port — the drop happens in the kernel, before `accept()` |
| [`plane-c/src/hl7_listener.py`](plane-c/src/hl7_listener.py) | E6a, E6b | Mutual TLS on MLLP, the per-peer connection cap and the bounded global pool are implemented in the listener itself and toggled by its flags |
| [`plane-b/certs/make-certs.sh`](plane-b/certs/make-certs.sh), [`plane-c/certs/make-certs.sh`](plane-c/certs/make-certs.sh) | E2b, E2c, E6a | Generate the CA, the server or listener certificate and the per-client certificates. TLS material is never versioned; these regenerate it |

In E2d and E6b the toggled control is isolated deliberately. The connection cap
(E2d) and the bounded global pool (E6b) are present in **both** attack
conditions, so the efficacy difference measures only the rate limit and only the
per-peer cap respectively, not the environment they sit in.

## Measured components

The legitimate system under test — what the attacks are measured against.

| Script | Role |
|---|---|
| [`plane-b/src/patient.py`](plane-b/src/patient.py) | One simulated bedside monitor publishing a vital sign at a fixed rate, with a sequence number and send timestamp per message |
| [`plane-b/src/collector.py`](plane-b/src/collector.py) | The ward subscriber; records every message received, with its receive time, so delivery ratio and latency can be computed against what was sent |
| [`plane-b/src/monitor.py`](plane-b/src/monitor.py) | Samples the target process's CPU, resident memory and connection count by PID — this is how a control's cost is measured |
| [`plane-b/src/adapter.py`](plane-b/src/adapter.py) | The ward → clinical bridge in stub form; stands in for the MQTT→DDS link |
| [`plane-b/src/clinical_stub.py`](plane-b/src/clinical_stub.py) | The stub clinical consumer at the far side of that boundary |
| [`plane-c/src/hl7_gateway.py`](plane-c/src/hl7_gateway.py) | The legitimate peer: subscribes to the ward topics, turns each reading into an `ORU^R01` with IEEE 11073 codes, sends it over MLLP |
| [`plane-c/src/hl7_listener.py`](plane-c/src/hl7_listener.py) | The E6 target: the MLLP server at the clinical IT boundary |
| [`plane-c/src/hl7util.py`](plane-c/src/hl7util.py) | Shared MLLP framing and nomenclature codes, so gateway, listener and both attacks agree on message shape |

## Orchestration

A *cell* is one condition at one scale for one repetition. A *sweep* runs every
cell of an experiment and aggregates them.

| Script | What it runs |
|---|---|
| [`plane-b/run.py`](plane-b/run.py) | One E2 cell on loopback |
| [`plane-b/run_gns3.py`](plane-b/run_gns3.py) | One E2 cell on GNS3: places components with `docker exec`, collects with `docker cp`, and applies the validity checks |
| [`plane-b/sweep.sh`](plane-b/sweep.sh) | The full loopback E2 sweep, E2a–E2c across 10, 30 and 60 patients |
| [`plane-b/sweep_gns3.sh`](plane-b/sweep_gns3.sh) | The GNS3 E2 sweep: resumable, retries invalid runs, stops if the topology goes down |
| [`plane-b/e2c_matrix.sh`](plane-b/e2c_matrix.sh) | E2c, the combined hardened posture across the scale matrix |
| [`plane-b/e2d_early.sh`](plane-b/e2d_early.sh) | E2d, the early-flood variant — the measurement that puts variance into delivery so efficacy can be tested |
| [`plane-b/run_bc.py`](plane-b/run_bc.py) | One ward → clinical boundary cell |
| [`plane-b/run_fixes.sh`](plane-b/run_fixes.sh) | The three review-fix runs: `noconnect` and `distributed`. Additive — it does not touch existing results |
| [`plane-b/setup.sh`](plane-b/setup.sh) | One-command rebuild of the plane-B environment inside Kali |
| [`plane-b/gns3_build_e2.py`](plane-b/gns3_build_e2.py) | Builds the E2 topology through the GNS3 REST API. Idempotent |
| [`plane-c/run_e6.py`](plane-c/run_e6.py) | One E6 cell on loopback |
| [`plane-c/run_gns3_e6.py`](plane-c/run_gns3_e6.py) | One E6 cell on GNS3, reusing plane B's validity checks |
| [`plane-c/sweep_e6.sh`](plane-c/sweep_e6.sh) | The 80-run loopback E6 sweep |
| [`plane-c/sweep_gns3_e6.sh`](plane-c/sweep_gns3_e6.sh) | The GNS3 E6 sweep |
| [`plane-c/gns3_build_e6.py`](plane-c/gns3_build_e6.py) | Builds the E6 topology: ward and clinical segments joined by a router. Idempotent |
| [`plane-b/Dockerfile`](plane-b/Dockerfile), [`plane-c/Dockerfile`](plane-c/Dockerfile) | The GNS3 node images, `iomt-node:1.0` and `iomt-node:1.1` |

Both orchestrators honour `E2_RESULTS_DIR` / `E6_RESULTS_DIR`, which redirects
output to a throwaway directory so an ad-hoc run cannot overwrite recorded
results.

## Analysis

| Script | What it produces |
|---|---|
| [`plane-b/analyze.py`](plane-b/analyze.py) | The metrics, bootstrap confidence intervals and Mann–Whitney tests for E2, and the E2 plots. **Plane C imports its statistics**, so both planes are computed the same way |
| [`plane-b/analyze_gns3.py`](plane-b/analyze_gns3.py) | Runs a plane's analyser over GNS3 results, applies the clock correction from the sweep's clock log, and writes both measured and corrected latencies |
| [`plane-b/analyze_bc.py`](plane-b/analyze_bc.py) | End-to-end delivery and per-leg latency for the boundary runs |
| [`plane-c/analyze_e6.py`](plane-c/analyze_e6.py) | The E6 summary — CSV only |
| [`figures/plot_e6.py`](figures/plot_e6.py) | The E6 plots, which `analyze_e6.py` does not draw. Reads the committed summaries |
| [`figures/make_topology_figures.py`](figures/make_topology_figures.py) | The E2 and E6 topology figures, from the GNS3 project file |
| [`figures/architecture.tex`](figures/architecture.tex) + [`build_architecture.sh`](figures/build_architecture.sh) | The three-plane architecture figure. The TikZ source is the progress report's Figure 1, extracted verbatim, so the README and the report show one diagram rather than two drawings of the same thing |

## Clock logs

[`plane-b/gns3_clock_e2.csv`](plane-b/gns3_clock_e2.csv) and
[`plane-c/gns3_clock_e6.csv`](plane-c/gns3_clock_e6.csv) record the GNS3 VM's
clock against the host's, sampled throughout each sweep. They are inputs to
`analyze_gns3.py`, which resolves them relative to each plane's directory, so
they stay here rather than in `data/`.
