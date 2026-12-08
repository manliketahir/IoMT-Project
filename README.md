# IoMT Attack and Mitigation Evaluation Environment

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24946589.svg)](https://doi.org/10.5281/zenodo.24946589)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A non-learning evaluation environment for Internet of Medical Things (IoMT)
attacks and the mitigations against them. The environment is organised as three
planes — sensor, ward and clinical — and each experiment measures two things for
one security control: its **cost** when the system is calm, and its **efficacy**
when the system is under attack.

![The three-plane environment](figures/architecture.png)

*Solid arrows are legitimate data flow, dashed arrows are attacker actions, and
the thin line joins Open vSwitch to its SDN controller. In each plane the
attacker's position is the dashed box below the components, the mitigations
evaluated there are on the right, and the measurement points are in italics on
the left. The vertical dashed path is E5, lateral movement from a compromised
border host into the clinical segment. This is Figure 1 of the progress report,
built from the same TikZ source
([`scripts/figures/architecture.tex`](scripts/figures/architecture.tex)).*

Every experiment uses the same four-condition, mitigation-first design:

| Condition | Attack | Mitigation |
|---|---|---|
| `baseline` | no | no |
| `mitig` | no | yes |
| `attack` | yes | no |
| `attack_mitig` | yes | yes |

From which: **cost** = `mitig` − `baseline`, **efficacy** = `attack_mitig` −
`attack`, and **residual risk** = `attack_mitig` − `baseline`. Results are
reported as medians over repeated runs with bootstrap 95 % confidence intervals
and Mann–Whitney *U* tests. Both planes import one implementation of those
statistics ([`scripts/plane-b/analyze.py`](scripts/plane-b/analyze.py)), so
figures from different planes are directly comparable.

---

## Status

> **E2 and E6 run on a GNS3-emulated network**, with one container per role on
> emulated Ethernet, at 10 patients. This is the platform for all further work.
> The original single-host loopback harness is **retired**; its results (at
> 10/30/60 patients) are kept below as the earlier-stage results.

Seven experiments are planned, laid out across the three planes exactly as the
figure above shows them. **Two are complete.**

### Plane A — sensor

Contiki-NG motes under Cooja. **Not implemented**; the build plan is in
[docs/plane-a-guide.md](docs/plane-a-guide.md).

| | Attack | Control evaluated | Status |
|---|---|---|---|
| **E1** | RPL decreased-rank and blackhole, separately and combined | Trust-based isolation with rank validation | Needs the Contiki-NG / Cooja sensor plane |
| **E7** | Falsified readings injected through the bridge by a rogue mote | OSCORE mote↔bridge, identity-to-topic binding, plausible-range check | Needs the sensor plane and the A–B bridge |

### Plane B — ward

MQTT over Mosquitto. The attacker is a container on the ward segment.

| | Attack | Control evaluated | Status |
|---|---|---|---|
| **E2** | Connection exhaustion; malformed frames; unauthorised publish | Connection cap, per-source rate limit (nftables), mutual TLS, per-topic ACL | ✅ **Complete** — loopback (E2a–E2d, 10/30/60 patients) and GNS3 (E2a, E2b, 10 patients) |
| **E3** | Spoofed IP–MAC pairings on the ward segment | SDN IP–MAC binding | Needs Open vSwitch + an SDN controller |
| **E5** | Lateral movement from a compromised border host into the clinical segment | Ward segmentation policy | Needs Open vSwitch + an SDN controller |

### Plane C — clinical

HL7 v2 over MLLP (IHE PCD-01), and the DDS stage that is not yet deployed.

| | Attack | Control evaluated | Status |
|---|---|---|---|
| **E4** | Rogue DDS participants | Tiered DDS Security | Needs an OpenICE/DDS deployment |
| **E6** | Result tampering (forged `ORU^R01`); connection exhaustion | nftables allow-list, mutual TLS on MLLP, per-peer connection cap over a bounded global pool | ✅ **Complete** — loopback (E6a, E6b, 30 patients) and GNS3 (E6a, E6b, 10 patients) |

### The boundary between them, and what 'cross-plane' does not mean here

Each completed experiment is measured within a single plane. E2 attacks the
ward broker and E6 attacks the clinical listener; neither is a cross-plane
experiment, and neither is presented as one.

Separately from both, a ward → clinical boundary run measures delivery and
latency along the whole path from a bedside monitor to a clinical consumer,
which the E2 analysis cannot do because it stops at the broker. It is a third
run with its own code path ([`run_bc.py`](scripts/plane-b/run_bc.py)), not a
mode of E2 or E6:

```
patient.py → ward broker → adapter.py → clinical_stub.py
            └── plane B ──┘   pivot    └─ plane C (stub) ─┘
```

The run reuses E2's patient monitors and broker configurations, so the workload
is identical and the two sets of numbers are comparable; the adapter also
timestamps each reading as it pivots, which is what allows the end-to-end
latency to be separated into a ward leg and a bridge leg. Two limits bound what
the run establishes. The clinical end is
[`clinical_stub.py`](scripts/plane-b/src/clinical_stub.py), which is not
OpenICE/DDS and not the HL7 listener, and the segment crossing is a plain TCP
socket on loopback. At 3 repetitions, with overlapping confidence intervals,
the run establishes the measurement path rather than a result. Further detail
is in [experiments/bc-boundary/](experiments/bc-boundary/).

Two further distinctions are kept separate here:

- E6 on GNS3 is deployed across two segments; however, it is tested within one.
  The ward (`10.0.6.0/24`) and clinical (`10.0.7.0/24`) segments are joined by
  a router and the gateway's MQTT subscription crosses it, yet the MLLP hop
  under test and the attacker are both inside plane C. Spanning a boundary and
  testing one are separate claims, and only the second is made here.
- E5 is the experiment that attacks across a boundary, namely lateral movement
  from a compromised border host into the clinical segment, shown as the
  vertical dashed path in the figure above. It is not implemented.

Two pieces of infrastructure gate the five remaining experiments: **Open
vSwitch with an SDN controller** in the GNS3 network (E3, E5), and an
**OpenICE/DDS deployment** (E4). E1 and E7 need the sensor plane stood up.

---

## Repository layout

```
README.md              This file
LICENSE                MIT
CITATION.cff           How to cite this work

docs/                  Written record: the implementation report, the
                       reproduction guide, the threat model, the GNS3 guides
                       and each experiment's plan and as-built notes
experiments/           What each experiment does and the workflow that runs it,
                       plus the GNS3 project file that defines the topologies
scripts/               All code: the plane-B and plane-C harnesses (components,
                       attacks, mitigations, orchestration, analysis) and the
                       figure generators
results/               Aggregated results: summaries, clock-corrected
                       summaries, cross-environment comparisons, sweep logs
data/                  The raw per-repetition datasets, archived and checksummed
figures/               Architecture and topology diagrams, result plots,
                       implementation screenshots
```

Start at [docs/implementation-report.md](docs/implementation-report.md) for the
full written account, or [docs/reproduction.md](docs/reproduction.md) to run it.

**A note on where the configuration files live.** The Mosquitto configurations
([`scripts/plane-b/mosquitto/`](scripts/plane-b/mosquitto/)), the ACL, the
nftables scripts and the certificate generators sit inside the harness tree
rather than in a separate top-level directory. That is deliberate: the
orchestrators resolve them relative to their own directory (`run.py` opens
`mosquitto/baseline.conf`, `e2d_early.sh` calls `src/ratelimit.sh`), and the
GNS3 deployment copies each plane's directory into the VM whole. Moving them
would break both. [`experiments/`](experiments/) links to each one from the
experiment that uses it.

---

## Results

The GNS3 results are the current ones. The loopback results are kept because
they cover scales and sub-experiments (E2c, E2d at 10/30/60 patients) that have
not been re-run on GNS3.

### E2 — ward MQTT broker, on GNS3

10 patients, 10 repetitions, all 80 runs valid.

![E2 topology on GNS3](figures/topology-e2-gns3.png)

| Sub-exp. | Condition | PDR | Latency, ms (as measured) | Attack outcome |
|---|---|---|---|---|
| E2a | baseline | 1.00 | 0.811 (0.73) | — |
| E2a | mitig | 1.00 | 0.822 (0.74) | — |
| E2a | attack | 1.00 | 0.822 (0.74) | flood 400/400 connected |
| E2a | attack_mitig | 1.00 | 0.811 (0.73) | flood 311–312 connected, 60 refused |
| E2b | baseline | 1.00 | 0.789 (0.71) | — |
| E2b | mitig | 1.00 | 0.922 (0.83) | — |
| E2b | attack | 1.00 | 0.822 (0.74) | unauthorised publish accepted; malformed frame parsed |
| E2b | attack_mitig | 1.00 | 0.911 (0.82) | both blocked at TLS (300 of 300 attempts) |

- **Cost:** E2a +0.011 ms (*p* = 0.031); E2b +0.133 ms (*p* = 0.00018).
- **Efficacy:** delivery stays at 1.00, as on loopback, because the patients
  connect before the attack. E2d is what measures efficacy on delivery, and it
  has not yet been re-run on GNS3. The attack outcomes above were identical in
  all ten repetitions.
- **What the network adds:** about 0.8 ms end to end, roughly twice the
  0.36–0.52 ms loopback floor at the same scale.

### E6 — clinical HL7 v2 over MLLP, on GNS3

10 patients, 10 repetitions, all 80 runs valid.

![E6 topology on GNS3](figures/topology-e6-gns3.png)

| Sub-exp. | Condition | Delivery | ACK latency, ms (as measured) | Attack outcome |
|---|---|---|---|---|
| E6a | baseline | 1.00 | 0.451 (0.406) | — |
| E6a | mitig | 1.00 | 0.554 (0.499) | — |
| E6a | attack | 1.00 | 0.477 (0.429) | 299 forged results, all accepted and stored |
| E6a | attack_mitig | 1.00 | 0.571 (0.514) | forger never connects; 0 accepted |
| E6b | baseline | 1.00 | 0.857 (0.771) | — |
| E6b | mitig | 1.00 | 0.863 (0.777) | — |
| E6b | attack | **0.00** | — | flood holds all 100 slots; 800 refused, incl. all 600 gateway attempts |
| E6b | attack_mitig | **1.00** | 0.872 (0.785) | flood capped at 20 slots, 280 refused |

| E6a — result tampering | E6b — connection exhaustion |
|---|---|
| ![E6a on GNS3](figures/gns3/e6a_summary.png) | ![E6b on GNS3](figures/gns3/e6b_summary.png) |

- **Cost:** E6a (allow-list + mutual TLS) +0.103 ms (*p* = 0.00018), against
  +0.051 ms on loopback. E6b's per-peer cap costs nothing measurable
  (+0.006 ms, *p* = 0.17).
- **Efficacy:** the same as loopback. Forged-result acceptance falls from 1.000
  to 0.000; gateway delivery under the flood goes from 0.00 to 1.00
  (*p* = 1.59 × 10⁻⁵). Every count above was identical in all ten repetitions.
- **What the network adds:** the MLLP round trip is about 0.45 ms on a
  persistent connection (E6a) and 0.86 ms with one connection per message
  (E6b), roughly 2.4× and 2.0× loopback. Indicative only: loopback E6 ran at
  30 patients.
- Efficacy for E6a is read on **forged acceptance**, not on delivery: an
  integrity attack adds false data rather than removing true data, and
  legitimate delivery stays at 1.00 in all four conditions. The forged value is
  deliberately plausible, so validation is not the defence being credited.
- The single TLS failure the listener logs in each mutual-TLS run is the
  orchestrator's readiness probe (a plain TCP connect from inside the listener
  container), not an attack.

### The clock correction

On the development host WSL 2 keeps the Windows hypervisor on.

- VirtualBox's GNS3 VM froze for minutes at a time there (kernel soft lockups
  of 45–239 s), even at 2 vCPUs with nested virtualization off, and was
  rejected.
- The VMware Workstation GNS3 VM is stable, but its virtual clock runs at a
  measured, steady **0.900** of real time (0.89987–0.90013 over 151 minutes,
  against Windows' NTP-synced clock). The factor held at 0.89986–0.90010 over
  the 120-minute E6 sweep.
- Counts, delivery ratios, attack outcomes, CPU % and Mann–Whitney *p*-values
  are unaffected by that factor.
- **Absolute latencies read 10 % low.** The GNS3 latencies above are corrected
  (measured ÷ 0.900), and `analyze_gns3.py` writes both values.
- Every run is also checked, and repeated, if a node restarted, a patient's log
  is short, the VM kernel logged a stall, or any patient went more than 3 s
  between readings.

### Earlier-stage loopback results

<details>
<summary>E2 at 60 patients, E6 at 30 patients, and the B→C boundary</summary>

**E2 — ward MQTT broker (60 patients, 10 repetitions)**

| Sub-exp. | Condition | PDR | Latency (ms) | Broker CPU (%) | Attack outcome |
|---|---|---|---|---|---|
| E2c | baseline | 1.00 | 0.34 | 0.81 | — |
| E2c | mitig | 1.00 | 0.40 | 1.15 | — |
| E2d | baseline | 1.00 | 0.37 | 0.84 | — |
| E2d | attack | **0.00** | — | 0.16 | 400 established, 0 refused |
| E2d | attack_mitig | **0.63** | 0.37 | 0.58 | 337 established, 63 refused |

- The combined hardened posture (E2c) costs about **0.06 ms** of latency and
  0.34 points of broker CPU at 60 patients (*p* = 0.00018). At 10 patients the
  difference is not significant (*p* = 0.47), so the cost figure is
  scale-sensitive.
- **E2d is the early-flood variant.** In E2a–E2c the patients connect before the
  attack and hold their connections, so delivery never falls and the efficacy
  test has no variance to work with. E2d starts the flood 10 s ahead of the
  patients so delivery can fall, and it does: **0.00 → 0.63** with the
  per-source rate limit, *p* = 2.43 × 10⁻⁵. The connection cap is present in
  both attack conditions, so efficacy isolates the rate limit alone.
- Recovery is partial, not total: a per-source rate limit slows new connection
  attempts, so a persistent flood retains part of the connection table.

**E6 — clinical HL7 v2 over MLLP (30 patients, 10 repetitions, 80 runs)**

| Sub-exp. | Condition | Delivery | ACK latency (ms) | Forged accepted | Forged persisted | Peak conns |
|---|---|---|---|---|---|---|
| E6a | baseline | 1.00 | 0.186 | — | — | — |
| E6a | mitig | 1.00 | 0.237 | — | — | — |
| E6a | attack | 1.00 | 0.188 | **1.000** | **300** | — |
| E6a | attack_mitig | 1.00 | 0.239 | **0.000** | **0** | — |
| E6b | baseline | 1.00 | 0.435 | — | — | 1 |
| E6b | mitig | 1.00 | 0.435 | — | — | 1 |
| E6b | attack | **0.00** | — | — | — | 100 (pool full) |
| E6b | attack_mitig | **1.00** | 0.416 | — | — | 21 |

E6a cost **+0.051 ms** (*p* = 0.00018). E6b efficacy is total, **0.00 → 1.00**
(*p* = 1.59 × 10⁻⁵), and the cap costs nothing measurable when calm
(*p* = 0.97). Note that listener CPU *falls* under attack (1.43 % → 0.78 %) —
that is the outage, not efficiency, since the listener holds idle sockets and
processes almost no messages.

**Ward → clinical boundary (30 patients, 3 repetitions — preliminary)**

| Posture | End-to-end PDR | End-to-end (ms) | Ward leg | Bridge leg |
|---|---|---|---|---|
| plain | 1.00 | 0.493 | 0.400 | 0.091 |
| hardened | 1.00 | 0.491 | 0.400 | 0.089 |

This is a separate run from E2 and E6, not a mode of either, as described in
[the boundary section above](#the-boundary-between-them-and-what-cross-plane-does-not-mean-here).
The two legs are separated at the adapter, which timestamps each reading as it
pivots from the ward side to the clinical side.

There is no measurable difference between the postures at 3 repetitions; the
confidence intervals overlap, so this supports no claim in either direction.
The clinical consumer here is a stub rather than OpenICE/DDS, and the crossing
is a loopback TCP socket, so the run establishes the boundary and the
measurement path, and nothing regarding clinical middleware or what a real
segment hop costs.

</details>

### Across protocols

Mutual TLS costs **+0.06 ms on MQTT** and **+0.051 ms on HL7/MLLP** on loopback
— same machine, same certificate authority, same statistics — which suggests
the cost is a property of the control rather than of the protocol. This
comparison is indicative rather than controlled: the runs differ in scale (60
against 30 patients) and the plane-B figure bundles the connection cap, rate
limit and ACL together with TLS.

---

## What the GNS3 migration exposed

- **TLS version.** The GNS3 broker (Debian's Mosquitto 2.0.11) negotiates
  **TLS 1.3** even with `tls_version tlsv1.2`; the loopback broker used TLS 1.2.
  Mutual-TLS costs from the two environments are therefore not like for like.
- **`attack_malformed.py` mislabelled its outcome under TLS 1.3.** It took a
  completed client-side handshake to mean its bytes reached the MQTT parser.
  It also sent before reading, which raced the server's certificate-required
  alert and lost it in 52 of 300 attempts. Under TLS it now reads before
  sending, and it writes `attack_tally.csv` with every attempt's outcome. The
  TLS 1.2 path is unchanged, so the loopback results are unaffected.
- **AppArmor.** The GNS3 VM confines Mosquitto to `/etc/mosquitto/`, so the
  orchestrator stages the broker's config, certificates and ACL there for each
  run.

---

## Reproducing it

Full instructions, for both environments and for a fresh machine, are in
[docs/reproduction.md](docs/reproduction.md). In short:

```bash
# Figures, from the committed results — no testbed needed
bash scripts/figures/build_architecture.sh
python scripts/figures/make_topology_figures.py
python scripts/figures/plot_e6.py
```

```bash
# The GNS3 sweeps, on the GNS3 VM, after building the topologies from the host
cd ~/testbed && bash sweep_gns3.sh 10 60 e2a e2b
cd ~/plane-c && bash sweep_gns3_e6.sh 10 60 e6a e6b
```

The raw datasets in [`data/`](data/) let the analysis be re-run without
re-running the sweeps. See [data/README.md](data/README.md).

---

## Current limitations

These are deliberate simplifications of the present implementation, recorded so
they are not mistaken for oversights.

1. **The GNS3 network is switched, but not software-defined.** The switches are
   plain learning switches; Open vSwitch and the SDN controller are not yet
   stood up. The results therefore still cover host- and application-layer
   controls only — broker configuration, mutual TLS, nftables packet filtering,
   listener connection limits. E3 and E5 cannot run until that layer exists. On
   GNS3, E2 and E6 run at 10 patients only, and E2c and E2d have not been
   re-run there.
   - The emulated links are not bandwidth-limited, so the floods are not
     constrained as a remote attacker's would be, and every node shares the
     GNS3 VM's two CPUs.
   - The source separation is cleaner than a real deployment's: every node has
     its own address and there is no NAT. The efficacy figures for source-based
     controls (allow-list, per-source rate limit, per-peer cap) are therefore
     best read as an **upper bound**. The shared-address case is testable on
     GNS3 but has not been tested yet.
2. **GNS3 timing depends on the host.** On a host where WSL 2 keeps the Windows
   hypervisor on, the VMware GNS3 VM's clock runs at 0.900 of real time. GNS3
   latencies are corrected for it, using the clock log recorded during each
   sweep.
3. **Reporting cadence.** The HL7 gateway reports one message per reading rather
   than in 60 s charting-style batches, which would yield too few messages per
   run to support a median with a confidence interval. Batching changes the
   connection duty cycle and can be added as a factor.
4. **Validation is split and kept out of the timing path.** HL7 conformance
   validation costs roughly 3.4 ms, about 30 times the cost of mutual TLS, so
   including it in the acknowledgment path would bury the effect being measured.
   The listener validates structurally by default and conformance validation is
   a separate factor. The library does not range-check values, so the
   physiological plausibility check is implemented here.
5. **Consequence boundary.** Claims extend to "a forged value was accepted and
   persisted" and no further. No physiology model is coupled in, so nothing is
   claimed about clinical outcome.
6. **Clinical middleware.** The clinical consumer is the HL7 listener line, not
   OpenICE over DDS. E6 establishes the HL7 precedent for plane C
   independently of that dependency. On GNS3 the gateway subscribes to the ward
   broker across the plane boundary, in place of the MQTT→DDS link.

---

## Future work

In rough order:

1. Re-run E2d (the efficacy measurement on delivery) and E2c on GNS3.
2. Take the ward → clinical boundary run from 3 repetitions to 10. The E6
   topology now provides a real boundary to run it across.
3. Add Open vSwitch and an SDN controller to the GNS3 network, then build E3
   (SDN IP–MAC binding) and E5 (ward segmentation and lateral movement).
4. E4 (tiered DDS Security), which depends on an OpenICE/DDS deployment. That
   deployment would also let E6 run through the DDS stage.
5. E1 and E7 on the sensor plane, which require the Contiki-NG / Cooja
   simulation to be brought up beyond its documented setup.

Two infrastructure improvements would strengthen every later result. A GNS3
server that doesn't go through the Windows hypervisor would remove the clock
correction. And a shared-address test, with attacker and patients behind one
address, would measure what source-based controls achieve when they cannot
cleanly separate the two.

---

## Scope and intended use

This is a self-contained measurement environment. Every component, attacker and
target in it is part of the testbed and runs on the author's own machine or
inside the author's own GNS3 virtual machine. The attack scripts exist to
generate the stimulus a defence is measured against; they target only the
testbed's own broker and listener, and they are not written to be pointed
anywhere else.

## Citation

This environment is archived on Zenodo. If you use it or its data, please cite
it.

> Minhas, M. T. (2026). *IoMT Attack and Mitigation Evaluation Environment*
> (Version 1.0.0) [Software]. Zenodo. https://doi.org/10.5281/zenodo.24946590

Two DOIs exist, and they are not interchangeable:

| DOI | Resolves to | Use it when |
|---|---|---|
| [10.5281/zenodo.24946589](https://doi.org/10.5281/zenodo.24946589) | all versions — always the latest | referring to the project in general; this is the badge above |
| [10.5281/zenodo.24946590](https://doi.org/10.5281/zenodo.24946590) | version 1.0.0 exactly | citing the specific code and data behind the results reported here |

**Cite the version DOI in a paper.** The numbers in this README were produced by
the code and data in release 1.0.0; the all-versions DOI will move when a later
release is published, and would no longer point at what you measured.

[CITATION.cff](CITATION.cff) carries the same metadata, and GitHub renders a
ready-made citation from it through "Cite this repository".

## License

MIT — see [LICENSE](LICENSE). This covers the code, the documentation and the
datasets in this repository.
