# Final implementation report

**IoMT Attack and Mitigation Evaluation Environment**
Release 1.0 · 7 December 2026
DOI: [10.5281/zenodo.24946590](https://doi.org/10.5281/zenodo.24946590) (this version) ·
[10.5281/zenodo.24946589](https://doi.org/10.5281/zenodo.24946589) (all versions)

This is the consolidated account of what was built, how it was measured, what
it found, and what it does not support. It is the entry point to the written
record; the per-experiment documents it links to hold the detail.

---

## 1. Summary

An evaluation environment for Internet of Medical Things security controls,
organised as three planes — sensor, ward and clinical. It is **non-learning**:
the controls under test are fixed configurations, not adaptive defences, which
is what makes a cost figure meaningful.

Every experiment measures one control twice, under the same four-condition
design: what it costs when the system is calm, and what it achieves when the
system is under attack.

**Two experiments are complete.** The results of record are from a GNS3-emulated
network. A single-host loopback harness was used for initial testing while the
experiments were developed; it is **deprecated**, and its results are reported
only as initial-testing results.

| | Plane | Target | Controls evaluated | Environments |
|---|---|---|---|---|
| **E2** | B — ward | Mosquitto MQTT broker | connection cap, per-source rate limit (nftables), mutual TLS, per-topic ACL | GNS3 (E2a, E2b, 10 patients). Initial testing on loopback: E2a–E2d, 10/30/60 patients |
| **E6** | C — clinical | HL7 v2 listener over MLLP | nftables allow-list, mutual TLS on MLLP, per-peer connection cap over a bounded global pool | GNS3 (10 patients). Initial testing on loopback: 30 patients |

Each of those is measured within a single plane: E2 attacks the ward broker and
E6 attacks the clinical listener, so neither is a cross-plane experiment.
Separately from both, a ward → clinical boundary run exists in preliminary form
(3 repetitions). It is a third run with its own code path, measuring the whole
path to a clinical consumer, which the E2 analysis cannot do because it stops
at the broker ([§5.4](#54-the-ward--clinical-boundary)). E1, E3, E4, E5 and E7
are designed but blocked on infrastructure that does not yet exist.

**The three findings that matter most:**

1. **The controls that work, work completely, and cost almost nothing.** Forged
   HL7 results go from universally accepted to universally refused (1.000 →
   0.000); gateway delivery under a connection flood goes from 0.00 to 1.00
   (*p* = 1.59 × 10⁻⁵). The per-peer cap costs no measurable latency
   (*p* = 0.17); mutual TLS costs about a tenth of a millisecond.
2. **Source-based rate limiting recovers only part of what it protects.**
   E2d restores delivery from 0.00 to 0.63, not to 1.00. A per-source rate
   limit slows how fast a source may open *new* connections; it does not evict
   a flood that is already seated. This is an initial-testing result: E2d has
   run only on the deprecated loopback harness so far.
3. **Measurement design decided two results.** The original E2 could not
   produce an efficacy *p*-value at all, and the first E6b build could not
   starve its target. Both were failures of the experiment, not of the
   defence — see [§6](#6-corrections-made-during-the-work).

---

## 2. What was built

![The three-plane environment](../figures/architecture.png)

*Figure 1 of the progress report. Solid arrows are legitimate data flow, dashed
arrows are attacker actions. In each plane the attacker's position is the dashed
box below the components, the mitigations evaluated there are on the right, and
the measurement points are in italics on the left. The vertical dashed path is
E5. Planes B and C carry the measured results; plane A, the SDN layer and the
DDS stage are drawn because they are part of the design, not because they are
built.*

### Plane B — the ward

Simulated bedside monitors publish vital signs over MQTT to a Mosquitto broker;
a ward collector subscribes and records what arrives. A resource monitor samples
the broker's CPU and memory by PID. This plane is complete and is the subject
of E2.

### Plane C — the clinical boundary

Where readings leave the ward and enter the hospital information system, as
HL7 v2 `ORU^R01` messages over MLLP — the IHE PCD-01 device observation
reporter path. A gateway subscribes to the ward broker, encodes each reading
with IEEE 11073 nomenclature codes, and sends it to a clinical listener, which
acknowledges. This plane is complete and is the subject of E6.

E6 was built in preference to E4 (tiered DDS Security over OpenICE) because it
needs no DDS stack and no OpenICE licence. It makes plane C real on its own,
rather than leaving the whole plane blocked on a dependency that has not been
resolved.

### Plane A — the sensor tier

Designed in [plane-a-guide.md](plane-a-guide.md) — Contiki-NG motes under
Cooja, RPL rank and blackhole attacks, trust-based isolation — but **not
implemented**. E1 and E7 depend on it.

### Two environments: initial testing and the platform of record

| | Loopback — initial testing | GNS3 — platform of record |
|---|---|---|
| Placement | all components on one host, over the loopback interface with `--bind` aliases | one Docker container per role, each with its own address on emulated Ethernet |
| Launch | local processes | `docker exec` into containers; results collected with `docker cp` |
| Scales | 10, 30, 60 patients | 10 patients |
| Status | **deprecated**; used only for initial testing | all results of record and all further work |

The experiment design, metrics and analysis are identical across both, so
results stay comparable. Only the harness that places and drives the components
is new. The loopback scripts were left untouched apart from one bug fix
([§6.4](#64-attack_malformedpy-mislabelled-its-outcome-under-tls-13)), so the
initial-testing results remain valid as initial-testing results. They are kept
because they cover what GNS3 has not yet been run at — three scales, and
sub-experiments E2c and E2d — and they are labelled as such wherever they are
quoted below.

---

## 3. Measurement design

### The four conditions

| Condition | Attack | Mitigation | Yields |
|---|---|---|---|
| `baseline` | no | no | the reference |
| `mitig` | no | yes | **cost** = `mitig` − `baseline` |
| `attack` | yes | no | the damage |
| `attack_mitig` | yes | yes | **efficacy** = `attack_mitig` − `attack` |

and **residual risk** = `attack_mitig` − `baseline` — what remains wrong even
with the defence working.

Running the mitigation *without* an attack is the point. A control that stops
an attack but costs more than the attack would have is not a good control, and
only the `mitig` cell can reveal that.

### Isolating the control under test

Where a control only takes effect in the presence of some other constraint,
that constraint is placed in **both** attack conditions, so the difference
measures one thing:

- **E2d** — the broker's connection cap is present in `attack` and
  `attack_mitig`. Only the nftables rate limit is toggled.
- **E6b** — the listener's bounded global pool (100 slots) is present in both.
  Only the per-peer cap is toggled.

### Choosing the efficacy metric

Delivery ratio is the natural efficacy metric, but only when the attack removes
true data. An **integrity** attack *adds* false data, leaving legitimate
delivery untouched; reading efficacy on delivery would then report a success
that never occurred. So E6a reads efficacy on **forged results accepted and
persisted**, and everything else reads it on delivery.

### Statistics

Medians over 10 repetitions, bootstrap 95 % confidence intervals, Mann–Whitney
*U* for cost and efficacy. One implementation —
[`scripts/plane-b/analyze.py`](../scripts/plane-b/analyze.py) — computes this
for both planes; plane C imports it unchanged. That is deliberate, so a
cross-plane comparison is not an artefact of two different statistics.

---

## 4. Implementation

### Components, attacks and controls

The full catalogue, file by file, is in
[scripts/README.md](../scripts/README.md). In outline:

| | Plane B | Plane C |
|---|---|---|
| Legitimate system | `patient.py`, `collector.py`, `monitor.py` | `hl7_gateway.py`, `hl7_listener.py`, `hl7util.py` |
| Attacks | `attack_conn_exhaust.py`, `attack_malformed.py`, `attack_distributed.py` | `attack_hl7_tamper.py`, `attack_hl7_exhaust.py` |
| Controls | `ratelimit.sh` (nftables), `mosquitto/*.conf`, `mosquitto/acl` | `hl7_allowlist.sh` (nftables); mutual TLS, per-peer cap and global pool inside `hl7_listener.py` |
| Orchestration | `run.py`, `run_gns3.py`, `sweep.sh`, `sweep_gns3.sh`, `e2c_matrix.sh`, `e2d_early.sh` | `run_e6.py`, `run_gns3_e6.py`, `sweep_e6.sh`, `sweep_gns3_e6.sh` |
| Analysis | `analyze.py`, `analyze_gns3.py`, `analyze_bc.py` | `analyze_e6.py` |

Three decisions behind the plane-C build, each settled against the real testbed
rather than assumed:

- **HL7 library: `hl7apy`.** It ships an `MLLPServer`, and it validates HL7
  conformance — but it does **not** range-check values, so the physiological
  plausibility check is ours. Conformance validation costs about 3.4 ms,
  roughly thirty times the cost of mutual TLS, so it is kept out of the
  acknowledgment timing path and offered as a separate factor; the listener
  validates structurally by default.
- **Network-layer allow-list: nftables.** Confirmed available on the kernel and
  permitted by the testbed's sudoers, so the strong form — a non-gateway peer
  never completes a TCP connection — is the one actually used. No weaker
  fallback was needed on any run.
- **The forged value is deliberately plausible** — a normal heart rate for a
  real bed. Making it absurd would let validation take credit for a defence it
  does not provide.

### The GNS3 network

Both topologies live in one GNS3 project,
[`experiments/gns3-project/CoEIA-IoMT.gns3`](../experiments/gns3-project/),
as two separately labelled networks: 31 nodes, 29 links.

| | |
|---|---|
| **E2** | one switched segment, `10.0.0.0/24` — broker `.10`, collector `.20`, attacker `.100`, patients `.101`–`.110` |
| **E6** | ward `10.0.6.0/24` (broker, 10 patients) and clinical `10.0.7.0/24` (listener `.10`, gateway `.20`, attacker `.100`), joined by a router at `10.0.6.1 \| 10.0.7.1` |

Only the gateway's MQTT subscription crosses the router — the stand-in for the
proposal's MQTT→DDS link. The MLLP hop under test and the attacker are both
inside plane C, as in the proposal's own diagram.

Two Docker images: `iomt-node:1.0` (Debian bookworm-slim plus Mosquitto,
nftables, tcpdump and a node's two Python packages) and `iomt-node:1.1`
(`1.0` plus the plane-C code and `hl7apy==1.3.5`, pinned to the version the
loopback E6 sweep used). Analysis libraries are deliberately absent from both:
analysis runs on the host.

### Platform choice, and the clock correction

VirtualBox's GNS3 VM was tried and **rejected**: on a host where WSL 2 keeps
the Windows hypervisor on, it froze for 45–239 s at a time with kernel soft
lockups, even at 2 vCPUs with nested virtualization off.

The VMware Workstation GNS3 VM is stable, but its virtual clock runs at a
measured, steady **0.900** of real time — 0.89987–0.90013 over 151 minutes of
E2 sweeping (34 samples), 0.89986–0.90010 over 120 minutes of E6 (26 samples),
against Windows' NTP-synced clock.

- **Unaffected:** counts, delivery ratios, attack outcomes, CPU percentages and
  every Mann–Whitney *p*-value — each of these is a ratio or a rank taken
  within the same clock.
- **Affected:** absolute latencies, which read 10 % low.

`analyze_gns3.py` reads the clock log recorded during each sweep and writes
both the measured and the corrected values. All GNS3 latencies quoted below are
corrected.

### Run validity

The first GNS3 sweep was silently corrupted when the topology was stopped
underneath it. The sweep drivers were rebuilt around that:

- **Resume** — a cell that finished wrote `DONE` and is skipped, so a stopped
  sweep restarts with the same command.
- **Retry** — a cell is rejected and re-run, up to three attempts, if a node
  restarted mid-cell, a patient's log is truncated, the broker failed to start,
  the VM kernel logged a stall, or any patient went more than 3 s between
  readings. Rejected attempts are kept under `results_invalid/` for inspection.
- **Abort** — if the topology is down, the sweep stops rather than recording 80
  bad runs.

All 160 GNS3 runs behind the results below passed these checks.

---

## 5. Results

Full tables are in the [top-level README](../README.md#results); the summaries
are in [`results/`](../results/). What follows is what they mean.

### 5.1 E2 — the ward broker

![E2 topology](../figures/topology-e2-gns3.png)

**Cost is real but small, and it scales.** On GNS3 at 10 patients the E2a cap
costs +0.011 ms (*p* = 0.031) and the E2b mutual-TLS-plus-ACL posture +0.133 ms
(*p* = 0.00018). In initial testing on loopback, the combined hardened posture costs about 0.06 ms
and 0.34 points of broker CPU at 60 patients (*p* = 0.00018), but at 10 patients
the same difference is not significant (*p* = 0.47) — so the cost figure is
scale-sensitive and should never be quoted without its scale.

**Efficacy needed a different experiment.** In E2a–E2c delivery stays at 1.00 in
every condition, including `attack`. The patients connect before the flood and
hold their connections, so nothing is ever lost for a defence to save and the
efficacy test has no variance to work with. **E2d** starts the flood 10 s ahead
of the patients. Delivery can then fall, and does:

| | PDR | Attack outcome |
|---|---|---|
| `attack` | **0.00** | 400 established, 0 refused |
| `attack_mitig` | **0.63** | 337 established, 63 refused |

*p* = 2.43 × 10⁻⁵ for efficacy; cost when calm is nil (*p* = 1).

These E2d figures are **initial-testing results** from the deprecated loopback
harness at 60 patients: E2d has not yet been re-run on GNS3. The fix it
demonstrates is to the measurement design rather than to the environment, and
the GNS3 harness already supports it; re-running it there is the first item of
future work ([§9](#9-status-and-next-steps)).

**Recovery is partial, and that is the finding.** 0.63 is not 1.00. A
per-source rate limit throttles how fast one source may open new connections;
it does not evict connections already seated, so a persistent flood keeps part
of the table. Reporting 0.63 as a success without that sentence would overstate
what the control does.

**What the emulated network adds:** about 0.8 ms end to end, roughly twice the
0.36–0.52 ms loopback floor at the same scale.

### 5.2 E6 — the clinical listener

![E6 topology](../figures/topology-e6-gns3.png)

**E6a, result tampering.** Without the controls, every forged `ORU^R01` was
accepted and stored — 299 of 299 on GNS3, 300 of 300 on loopback, identical in
all ten repetitions. With the allow-list and mutual TLS, the forger never
completes a TCP connection and acceptance is **0.000**. The cost is +0.103 ms
of ACK latency on GNS3 (*p* = 0.00018), +0.051 ms on loopback.

Legitimate delivery is 1.00 in all four conditions, which is the correct
behaviour for an integrity attack and the reason efficacy is read on forged
acceptance instead.

| E6a | E6b |
|---|---|
| ![E6a](../figures/gns3/e6a_summary.png) | ![E6b](../figures/gns3/e6b_summary.png) |

**E6b, connection exhaustion.** The flood fills all 100 global slots and the
gateway is locked out entirely: delivery **0.00**, with 800 connections refused
including all 600 of the gateway's own attempts. With the per-peer cap, the
flood's source is confined to 20 slots, 280 of its attempts are refused, and
the gateway delivers **everything** — 0.00 → 1.00, *p* = 1.59 × 10⁻⁵. The cap
costs nothing measurable when calm: +0.006 ms, *p* = 0.17.

In initial testing on loopback, listener CPU *falls* under this attack, 1.43 % → 0.78 %. That is
the outage, not efficiency: the listener is holding idle sockets and processing
almost no messages. A CPU graph alone would read it backwards.

**What the emulated network adds:** the MLLP round trip is about 0.45 ms on a
persistent connection (E6a) and 0.86 ms with one connection per message (E6b) —
roughly 2.4× and 2.0× loopback, though the loopback E6 ran at 30 patients, so
this is indicative rather than controlled.

### 5.3 Across protocols

In initial testing on the deprecated loopback harness, mutual TLS costs
**+0.06 ms on MQTT** and **+0.051 ms on HL7/MLLP** — same machine, same certificate authority, same statistics — which
suggests the cost is a property of the control rather than of the protocol.

This is indicative, not controlled: the two runs differ in scale (60 against
30 patients), and the plane-B figure bundles the connection cap, rate limit and
ACL together with TLS. The GNS3 figures cannot be compared across environments
either, because Debian's Mosquitto 2.0.11 negotiates TLS 1.3 there while the
loopback broker used TLS 1.2. On GNS3, the platform of record, mutual TLS plus
the ACL costs +0.133 ms on MQTT (E2b) and mutual TLS plus the allow-list
+0.103 ms on MLLP (E6a), both *p* = 0.00018 — the same order, though still not
like for like, since the accompanying control differs.

### 5.4 The ward → clinical boundary

This is not E2 or E6 crossing planes. It is a third run, driven by
[`run_bc.py`](../scripts/plane-b/run_bc.py), which chains plane B's components
to a stub consumer so that delivery and latency can be measured along the whole
path rather than stopping at the broker:

```
patient.py → ward broker → adapter.py → clinical_stub.py
            └── plane B ──┘   pivot    └─ plane C (stub) ─┘
```

The run reuses E2's patient monitors and broker configurations, so the workload
is identical to the E2 sweep and the two sets of numbers are comparable. The
adapter is the only process attached to both sides, acting as an MQTT client on
the ward side and a socket client on the clinical side; it also timestamps each
reading as it pivots, which is what allows the end-to-end latency to be
separated into a ward leg (patient → adapter, 0.400 ms) and a bridge leg
(adapter → consumer, 0.089–0.091 ms).

The run is preliminary: it was made in initial testing on the deprecated
loopback harness, at 3 repetitions against the completed experiments' 10.
End-to-end delivery is 1.00 under both the plain and the hardened posture, and
the latencies (0.493 ms against 0.491 ms) have overlapping confidence
intervals, so the result supports no claim in either direction. It is reported
because the measurement path works, not because the numbers settle anything.

Two limits bound what the run establishes. The clinical end is
[`clinical_stub.py`](../scripts/plane-b/src/clinical_stub.py), which is not
OpenICE/DDS and not the HL7 listener, and the segment crossing is a plain TCP
socket on loopback, so the bridge-leg figure is not what a real segment hop
costs. Further detail is in
[experiments/bc-boundary/](../experiments/bc-boundary/).

This report also keeps two distinctions separate. E6 on GNS3 is deployed across
the ward and clinical segments, which are joined by a router; however, what it
tests, namely the MLLP hop and the attacker, is wholly inside plane C.
Spanning a boundary and testing one are separate claims. The experiment that
attacks across a boundary is E5, lateral movement from a compromised border
host into the clinical segment, which is not implemented.

---

## 6. Corrections made during the work

Recorded because each changed a result, and because two of them were failures
of the experiment rather than of the defence.

### 6.1 The E2a "cap-only" caveat was wrong

The E2 write-up had carried a caveat that the per-source rate limit might not
have been applied, leaving E2a measuring the connection cap alone. On
re-checking, the rate limit was always applied. The caveat was removed and
`summary-final.csv` reflects the corrected reading. See
[e2-progress-fixes.md](e2-progress-fixes.md).

### 6.2 E2 could not measure efficacy at all

See [§5.1](#51-e2--the-ward-broker). The fix — starting the flood 10 s early —
is a change to the *measurement design*, and it is what turned E2 from an
experiment that reported a defence working into one that could show it working.

### 6.3 The first E6b build could not starve its target

A persistent connection holds its slot and cannot be evicted, so the original
flood achieved nothing. The threat described — exhaustion by an allowed peer —
only bites when there is a **bounded global pool** and the gateway
**re-acquires a slot per reading**. Both were added: the global ceiling of 100
is the environment, present in every E6b condition, and the per-peer cap is the
toggled mitigation. The same binding-constraint structure as E2d.

### 6.4 `attack_malformed.py` mislabelled its outcome under TLS 1.3

It took a completed client-side handshake to mean its bytes had reached the MQTT
parser — true under TLS 1.2, false under 1.3. It also wrote before reading,
which raced the server's certificate-required alert and lost it in 52 of 300
attempts. Under TLS it now reads before sending and writes `attack_tally.csv`
recording every attempt's outcome. The TLS 1.2 path is unchanged, so the
loopback results are unaffected.

### 6.5 Two environment facts the migration exposed

- **TLS version.** Debian's Mosquitto 2.0.11 negotiates TLS 1.3 even when
  configured with `tls_version tlsv1.2`. Mutual-TLS costs from the two
  environments are therefore not like for like.
- **AppArmor.** The GNS3 VM confines Mosquitto to `/etc/mosquitto/`, so the
  orchestrator stages the broker's configuration, certificates and ACL there
  for each run.

### 6.6 A naming correction

There are no E4 results. E4 is tiered DDS Security over OpenICE and remains
blocked on that deployment. The completed clinical-plane experiment is **E6**.

---

## 7. Threats to validity

Stated plainly, because several of them bound what the numbers mean.

1. **The network is switched, not software-defined.** The GNS3 switches are
   plain learning switches. Open vSwitch and an SDN controller are not stood
   up, so the results cover host- and application-layer controls only — broker
   configuration, mutual TLS, nftables filtering, listener connection limits.
   E3 and E5 cannot run until that layer exists.
2. **Source separation is cleaner than a real deployment's.** Every node has
   its own address and there is no NAT. The efficacy figures for source-based
   controls — allow-list, per-source rate limit, per-peer cap — are therefore
   best read as an **upper bound**. Behind a shared address they would do less.
   That case is testable on GNS3 and has not been tested.
3. **The links are not bandwidth-limited**, so the floods are not constrained
   as a remote attacker's would be, and every node shares the GNS3 VM's two
   CPUs.
4. **Scale.** GNS3 runs at 10 patients only; the 10/30/60 scaling curve comes
   from the deprecated loopback harness, used only for initial testing. E2c and E2d have not been re-run on GNS3,
   and E2d is the sub-experiment carrying the efficacy result.
5. **Timing depends on the host.** The 0.900 clock factor is a property of this
   host's hypervisor arrangement, not of GNS3. It is measured per sweep rather
   than assumed, and only absolute latencies need it.
6. **Reporting cadence.** The HL7 gateway sends one message per reading, not in
   60 s charting-style batches. Batching would give too few messages per run to
   support a median with a confidence interval, but it changes the connection
   duty cycle and is a factor that has not been varied.
7. **Validation is kept out of the timing path**, since at ~3.4 ms it would
   bury the ~0.1 ms effect being measured.
8. **Consequence boundary.** Claims extend to "a forged value was accepted and
   persisted" and no further. No physiology model is coupled in, so **nothing
   is claimed about clinical outcome**.
9. **Clinical middleware.** The clinical consumer is the HL7 v2 line, not
   OpenICE over DDS.
10. **Single host, single operator.** Every figure comes from one machine. No
    inter-host or multi-operator variance is captured.

---

## 8. What this release contains

| | |
|---|---|
| [`scripts/`](../scripts/) | The complete harness: components, attack stimuli, mitigation scripts and configuration, orchestration, analysis, figure generators |
| [`experiments/`](../experiments/) | Each experiment's description and workflow, and the GNS3 project that defines both topologies |
| [`results/`](../results/) | Aggregated summaries, clock-corrected summaries, cross-environment comparisons, analysis output, sweep logs |
| [`data/`](../data/) | 560 runs of raw per-repetition measurements, in three checksummed archives |
| [`figures/`](../figures/) | Architecture and topology diagrams (PNG and SVG), result plots for both environments, build screenshots |
| [`docs/`](.) | This report, the reproduction guide, the threat model, the GNS3 guides, and each experiment's plan and as-built record |

Everything regenerates from a clean clone. The figures are produced by
committed scripts from committed inputs — the topology diagrams are rendered
from the GNS3 project file itself, so they show the topology that actually ran.
[reproduction.md](reproduction.md) gives three routes, from redrawing the
figures in seconds to standing up the whole testbed.

Two datasets could not be included: the loopback E6 raw data and the B→C
boundary raw data were not preserved when the loopback harness was deprecated.
Their summaries are the complete record and are marked as such.

---

## 9. Status and next steps

**Complete:** E2 and E6 on GNS3, the platform of record, with validity-checked
runs and archived data; initial testing on the deprecated loopback harness.

**Next, in order:**

1. **Re-run E2d and E2c on GNS3.** E2d carries the efficacy result and has only
   ever run on loopback.
2. **Take the B→C boundary from 3 repetitions to 10**, across the E6 topology,
   which now provides a real routed boundary rather than a loopback stand-in.
3. **Add Open vSwitch and an SDN controller**, then build E3 (SDN IP–MAC
   binding) and E5 (ward segmentation and lateral movement).
4. **E4**, tiered DDS Security, once an OpenICE/DDS deployment exists. That
   deployment would also let E6 run through the DDS stage.
5. **E1 and E7** on the sensor plane, which needs the Contiki-NG / Cooja
   simulation brought up beyond its documented setup.

Two infrastructure improvements would strengthen every later result: a GNS3
server that does not run on top of the Windows hypervisor, which would remove
the clock correction entirely; and a shared-address test, which would measure
what source-based controls achieve when they cannot cleanly separate attacker
from patient.

---

## 10. The rest of the written record

| Document | What it covers |
|---|---|
| [reproduction.md](reproduction.md) | Reproduction and deployment, three routes |
| [threat-model.md](threat-model.md) | The attacker, and what each control actually bounds |
| [gns3-guide.md](gns3-guide.md) | How the GNS3 environment was built and the testbed migrated |
| [gns3-node-access.md](gns3-node-access.md) | Reaching and inspecting every node: consoles, SSH, captures |
| [e2-implementation-report.md](e2-implementation-report.md) | E2 in detail: setup, workflow, attacks, mitigations, challenges |
| [e2-progress-fixes.md](e2-progress-fixes.md) | The three review fixes and their results |
| [e6-plan.md](e6-plan.md) | Why E6 before E4, and the design decided in advance |
| [e6-build-status.md](e6-build-status.md) | E6 as built, including the mid-build corrections |
| [work-after-e2.md](work-after-e2.md) | The narrative bridge from E2 to E6 |
| [plane-b-harness.md](plane-b-harness.md) | The loopback plane-B harness |
| [plane-b-guide.md](plane-b-guide.md) | How plane B was built, day by day |
| [plane-a-guide.md](plane-a-guide.md) | The plane-A build plan — designed, not implemented |

---

## 11. Scope

This is a self-contained measurement environment. Every component, attacker and
target in it is part of the testbed and runs on the author's own machine or
inside the author's own GNS3 virtual machine. The attack scripts exist to
generate the stimulus a defence is measured against; they target only the
testbed's own broker and listener, default to the loopback address, and are not
written to be pointed anywhere else.
