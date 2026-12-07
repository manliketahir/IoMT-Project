# Work after E2 — the plane-C clinical bridge (E6)

A brief record of what was done once the plane-B experiments (E2) were
finished. Written 2026-11-07.

For the detail behind each point: [e6-plan.md](e6-plan.md)
(rationale and time plan) and
[e6-build-status.md](e6-build-status.md) (the as-built record).
E2 itself is written up in
[e2-implementation-report.md](e2-implementation-report.md).

## Where E2 left off, and why E6 next

E2 exercised plane B — the ward network: MQTT over Mosquitto, with rate
limiting (E2a), TLS (E2c) and a per-peer connection cap (E2d) as mitigations.
That plane is done and reported.

The next plane is plane C, the clinical layer, where device readings cross into
the hospital information system as **HL7 v2 messages over MLLP** (the standard
IHE PCD-01 "device observation reporter" path). E6 is the first experiment
built there because it is the cheapest and safest plane-C experiment to stand
up: it needs no DDS stack and no OpenICE licence, only an HL7 listener and a
gateway. Draft-5 names the HL7 line as the independent precedent that keeps
plane C standing even if OpenICE proves impractical — so E6 is the experiment
that makes plane C real on its own.

## What E6 is

E6 attacks the clinical HL7 listener in two ways, each with its own mitigation,
using the same mitigation-first, four-condition design as E2 (baseline, mitig,
attack, attack_mitig; cost = mitig − baseline, efficacy = attack_mitig − attack):

- **E6a — result tampering.** A peer forges a *plausible* vital sign (a normal
  heart rate for a real bed, not an absurd value) and sends it as a well-formed
  HL7 `ORU^R01`. Mitigations: a **network-layer allow-list** (nftables) so only
  the real gateway's address may reach the MLLP port, plus **mutual TLS** on the
  MLLP channel so an unauthenticated peer cannot complete the connection.
- **E6b — connection exhaustion.** A flood of connections tries to starve the
  listener so legitimate readings can no longer be delivered. Mitigation: a
  **per-peer connection cap** that confines any one source, on top of the
  listener's bounded global connection pool.

The experiment measures what the draft claims and nothing further: whether a
forged value is accepted and persisted (E6a), and whether the legitimate
gateway keeps delivering (E6b). No physiology model is coupled in, so no
clinical-outcome claim is made.

## Decisions settled before and during the build

All settled empirically against the real testbed, not by assumption:

1. **HL7 library: `hl7apy`.** Confirmed working; it ships an `MLLPServer`, which
   saved building a server loop. It does HL7 conformance validation but does
   **not** range-check values, so a physiological plausibility check is ours.
   Conformance validation costs ~3.4 ms (vs ~0.05 ms for TLS), so it is kept out
   of the ACK timing path and offered as a separate factor — the listener
   validates **structurally** by default.
2. **Network-layer allow-list: nftables.** Confirmed available on this kernel
   and permitted by the testbed sudoers, so the strong "never completes a TCP
   connection" form the draft describes is the one actually used — no weaker
   fallback was needed on any run.
3. **E6b redesign.** The first E6b build could not starve the gateway: a
   persistent connection holds its slot and cannot be evicted. The draft's
   threat ("exhaustion by an allowed peer") only bites with a **bounded global
   pool** and a gateway that **re-acquires a slot per reading**. Both were added
   — the global ceiling (100) is the environment present in every E6b condition;
   the per-peer cap is the toggled mitigation. This is the same binding-
   constraint structure as E2d.
4. **A correction to E2.** While settling the above, the E2a "cap-only" caveat
   turned out to be wrong — the rate limit was always applied. The E2 write-up
   should be corrected.

## What was built

Eleven files under `plane-c/` (plus `hl7apy` added to plane-B's
`requirements.txt`): shared MLLP/HL7 helpers, the listener (the E6 target, with
validation, mutual TLS, per-peer and global caps, and the allow-list), the
legitimate gateway (MQTT → HL7 → MLLP), the two attack stimuli, the nftables
allow-list script, a per-cell orchestrator, a sweep driver, the analysis
(which reuses plane B's bootstrap-CI and Mann–Whitney code unchanged), and the
TLS certificates. The build was smoke-tested across all four conditions of both
sub-experiments before the full run.

## The sweep and the results

The full sweep ran 80 runs — both sub-experiments × four conditions × 10
repetitions — at scale 30 (30 patients), 60 s each, ~92 minutes. Statistics are
10-rep medians with bootstrap 95% CIs and Mann–Whitney tests, matching E2.

**E6a — result tampering** (gateway delivery stayed at 1.0 throughout; efficacy
is read on forged acceptance, not delivery):

| condition | ACK latency (ms) | forged accepted | forged persisted |
|---|---|---|---|
| baseline | 0.186 | — | — |
| mitig (allow-list + mTLS) | 0.237 | — | — |
| attack | 0.188 | **1.000** | **300** |
| attack_mitig | 0.239 | **0.000** | **0** |

- TLS cost **+0.051 ms** (p = 0.00018) — essentially identical to E2c's +0.05 ms
  MQTT TLS cost, the directly-comparable cross-protocol figure.
- Forged acceptance **1.0 → 0.0**: the allow-list drops the forger at the TCP
  layer before the listener ever sees it; the mutual-TLS listener additionally
  refuses its certificate-less handshake.

**E6b — connection exhaustion**:

| condition | gateway delivery | ACK latency (ms) | peak connections |
|---|---|---|---|
| baseline | 1.0 | 0.435 | 1 |
| mitig (cap on) | 1.0 | 0.435 | 1 |
| attack | **0.0** | — | 100 (pool full) |
| attack_mitig | **1.0** | 0.416 | 21 |

- Efficacy is total: gateway delivery **0.0 → 1.0** (p = 1.6e-5).
- Cap cost is nil: 0.435 → 0.435 (p = 0.97).
- Mechanism: under attack the flood pins all 100 global slots and the gateway is
  locked out; the per-peer cap confines the flood's source to 20 slots, leaving
  the gateway served.

No allow-list fell back to the weaker in-listener form on any of the 80 runs.

## Status and what is pending

The E6 code is complete and the full sweep is done and analyzed
(`plane-c/results/e6_summary.csv`). Nothing has been committed — plane C sits
outside plane B's git repo, and the project is kept in a local repo with no
remote.

Small Draft-5 edits are still to be made: state the listener's bounded pool and
E6b's per-reading connections; split "the listener validates each message" into
conformance (hl7apy) + physiological plausibility (ours) and name the sweep's
mode (structural); change HAPI to hl7apy; correct the E2 "cap-only" caveat; and
decide the reported run length (60 s vs 600 s).
