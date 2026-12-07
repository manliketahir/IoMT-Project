# E6 — integrity and availability at the clinical HL7 boundary

**Plane C.** Where device readings cross out of the ward and into the hospital
information system, as **HL7 v2 `ORU^R01` messages over MLLP** — the standard
IHE PCD-01 "device observation reporter" path. A gateway subscribes to the ward
broker, turns each reading into an HL7 message with IEEE 11073 codes, and sends
it to the clinical listener. E6 attacks that listener.

![E6 topology on GNS3](../../figures/topology-e6-gns3.png)

E6 was built before E4 (tiered DDS Security over OpenICE) because it needs no
DDS stack and no OpenICE licence — only a listener and a gateway. It makes
plane C real on its own, independently of that dependency.

## The sub-experiments

| | Attack | Mitigation | The question |
|---|---|---|---|
| **E6a** | **Result tampering.** A peer forges a *physiologically plausible* vital sign for a real bed — a normal heart rate, not an absurd value — as a well-formed `ORU^R01` | nftables **allow-list** so only the gateway's address may reach the MLLP port, **+ mutual TLS** on the MLLP channel | Is a forged value accepted and stored, and what do the controls cost in acknowledgment latency? |
| **E6b** | **Connection exhaustion.** A flood of MLLP connections starves the listener so legitimate readings cannot be delivered | **Per-peer connection cap**, above the listener's bounded global pool | Does the legitimate gateway keep delivering, and what does the cap cost? |

### Two design points worth knowing

**The forged value is plausible on purpose.** `hl7apy` validates HL7
conformance but does not range-check values, so a physiological plausibility
check is ours — and an attacker who sends a *normal* heart rate walks straight
past it. Making the forgery plausible means validation is not quietly credited
with a defence it does not provide. The controls that do stop it are the
allow-list and mutual TLS, and the experiment measures exactly those.

**E6b was redesigned after the first build could not starve the gateway.** A
persistent connection holds its slot and cannot be evicted, so the flood
achieved nothing. The threat the draft describes — exhaustion by an allowed
peer — only bites when there is a **bounded global pool** and the gateway
**re-acquires a slot per reading**. Both were added. The global ceiling of 100
is the environment, present in every E6b condition; the per-peer cap is the
toggled mitigation. Same structure as E2d.

## What is measured

- **HL7 ACK latency** — message sent to acknowledgment received, median and
  bootstrap 95 % CI. This is the cost side.
- **Gateway delivery ratio** — the efficacy metric for E6b.
- **Forged results accepted and persisted** — the efficacy metric for E6a.
  Legitimate delivery stays at 1.00 in all four E6a conditions, which is correct
  for an integrity attack: it adds false data rather than removing true data,
  so efficacy cannot be read on delivery.
- **Listener CPU and resident memory**, sampled by PID.
- **Peak concurrent connections** on the listener.

Listener CPU *falls* under the E6b attack (1.43 % → 0.78 % on loopback). That is
the outage, not efficiency: the listener is holding idle sockets and processing
almost no messages.

## Running it

```bash
# GNS3, on the GNS3 VM (10 patients, 10 reps, 80 runs)
cd ~/plane-c && bash sweep_gns3_e6.sh 10 60 e6a e6b
python3 scripts/plane-b/analyze_gns3.py e6

# loopback (30 patients, 10 reps, 80 runs, ~90 min) — retired
cd scripts/plane-c
bash certs/make-certs.sh
bash sweep_e6.sh 10 60 30
python3 analyze_e6.py
```

`analyze_e6.py` writes CSV only; the plots come from
[`scripts/figures/plot_e6.py`](../../scripts/figures/plot_e6.py).

## Code and configuration

| | |
|---|---|
| Attacks | [`attack_hl7_tamper.py`](../../scripts/plane-c/src/attack_hl7_tamper.py) (E6a), [`attack_hl7_exhaust.py`](../../scripts/plane-c/src/attack_hl7_exhaust.py) (E6b) |
| Mitigations | [`hl7_allowlist.sh`](../../scripts/plane-c/src/hl7_allowlist.sh) (nftables allow-list); mutual TLS, the per-peer cap and the bounded global pool are implemented in [`hl7_listener.py`](../../scripts/plane-c/src/hl7_listener.py) and toggled by its flags |
| TLS material | [`certs/make-certs.sh`](../../scripts/plane-c/certs/make-certs.sh) — CA, listener and gateway certificates |
| Components | [`hl7_listener.py`](../../scripts/plane-c/src/hl7_listener.py) (the target), [`hl7_gateway.py`](../../scripts/plane-c/src/hl7_gateway.py) (the legitimate peer), [`hl7util.py`](../../scripts/plane-c/src/hl7util.py) (shared MLLP framing and codes) |
| Orchestration | [`run_e6.py`](../../scripts/plane-c/run_e6.py), [`run_gns3_e6.py`](../../scripts/plane-c/run_gns3_e6.py), [`sweep_e6.sh`](../../scripts/plane-c/sweep_e6.sh), [`sweep_gns3_e6.sh`](../../scripts/plane-c/sweep_gns3_e6.sh) |
| Analysis | [`analyze_e6.py`](../../scripts/plane-c/analyze_e6.py) — imports its statistics from plane B's `analyze.py`, unchanged |
| Topology | [`gns3_build_e6.py`](../../scripts/plane-c/gns3_build_e6.py) — ward `10.0.6.0/24` (broker `.10`, patients `.101`–`.110`), router `10.0.6.1 \| 10.0.7.1`, clinical `10.0.7.0/24` (listener `.10`, gateway `.20`, attacker `.100`) |

Only the gateway's MQTT subscription crosses the router — the stand-in for the
proposal's MQTT→DDS link. The MLLP hop under test and the attacker are both
inside plane C, as in the proposal's diagram.

## Results

| | |
|---|---|
| GNS3 | [`results/gns3/e6_summary_clock_corrected.csv`](../../results/gns3/e6_summary_clock_corrected.csv) · figures [`e6a`](../../figures/gns3/e6a_summary.png), [`e6b`](../../figures/gns3/e6b_summary.png) |
| Loopback | [`results/loopback/e6_summary.csv`](../../results/loopback/e6_summary.csv) · figures [`e6a`](../../figures/loopback/e6a_summary.png), [`e6b`](../../figures/loopback/e6b_summary.png) |
| Raw data | [`data/raw-gns3-e6.tar.gz`](../../data/). The loopback E6 raw data was not preserved — see [data/README.md](../../data/README.md) |
| Write-up | [`docs/e6-plan.md`](../../docs/e6-plan.md) (rationale), [`docs/e6-build-status.md`](../../docs/e6-build-status.md) (as-built, including the mid-build corrections) |

Headline numbers are in the top-level [README](../../README.md#results).

## Known gaps

- **Conformance validation is kept out of the timing path.** It costs about
  3.4 ms, roughly thirty times the cost of mutual TLS, so including it in the
  acknowledgment path would bury the effect being measured. The listener
  validates structurally by default; conformance validation is available as a
  separate factor.
- **The gateway reports one message per reading**, not in 60 s charting-style
  batches. Batching would give too few messages per run to support a median
  with a confidence interval, but it changes the connection duty cycle and
  could be added as a factor.
- **Consequence boundary.** Claims extend to "a forged value was accepted and
  persisted" and no further. No physiology model is coupled in, so nothing is
  claimed about clinical outcome.
- **The clinical consumer is the HL7 line, not OpenICE over DDS.** E4 remains
  blocked on that deployment.
- **The single TLS failure** the listener logs in each mutual-TLS run is the
  orchestrator's readiness probe — a plain TCP connect from inside the listener
  container — not an attack.
