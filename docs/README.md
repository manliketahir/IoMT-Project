# docs — the written record

**Start here:** [implementation-report.md](implementation-report.md) — the
consolidated account of what was built, how it was measured, what it found and
what it does not support. Every other document below is the detail behind one
part of it.

**To run it:** [reproduction.md](reproduction.md) — three routes, from
redrawing the figures in seconds to standing up the whole testbed.

## By subject

### The environment

| | |
|---|---|
| [gns3-guide.md](gns3-guide.md) | How the GNS3 environment was built and the testbed migrated onto it: the setup wizard, the WSL 2 conflict that ruled out VirtualBox, the container images, the topologies, and the scale decision |
| [gns3-node-access.md](gns3-node-access.md) | Reaching and inspecting every node — consoles, SSH, packet captures — and watching a single run end to end |
| [plane-b-harness.md](plane-b-harness.md) | The retired loopback plane-B harness, and its quick start |
| [plane-b-guide.md](plane-b-guide.md) | How plane B was built, day by day, with the reasoning at each step |
| [plane-a-guide.md](plane-a-guide.md) | The plane-A build plan: Contiki-NG under Cooja, E1 and E7, the A–B bridge. **Designed, not implemented** |

### E2 — the ward MQTT broker

| | |
|---|---|
| [e2-implementation-report.md](e2-implementation-report.md) | Environment, tools, workflow, the attack scenarios, the mitigation mechanisms, the outputs, and the challenges met along the way |
| [e2-progress-fixes.md](e2-progress-fixes.md) | The three review fixes and what each run showed: the threat model, the combined hardened posture (E2c), the pre-CONNECT flood, and the distributed rate-limit bypass |
| [threat-model.md](threat-model.md) | The attacker's assumed position, and what each control actually bounds — written for E2 and carried forward |

### E6 — the clinical HL7 listener

| | |
|---|---|
| [e6-plan.md](e6-plan.md) | Why E6 rather than E4, what carries over from E2, the chain under test, the sub-experiments and the run matrix |
| [e6-build-status.md](e6-build-status.md) | E6 as built, including the two design decisions taken mid-build and what they changed |
| [work-after-e2.md](work-after-e2.md) | The narrative bridge: where E2 left off, why plane C came next, and what the sweep found |

## A note on the per-experiment documents

[e2-implementation-report.md](e2-implementation-report.md),
[e6-plan.md](e6-plan.md) and [e6-build-status.md](e6-build-status.md) were
written while the work was in progress, so a few of them describe a state the
project has since moved past — most visibly, they predate the GNS3 migration
and read as though loopback were the platform. They are kept unedited as the
contemporaneous record of what was decided when, which is part of what the
repository is for. Where a statement in them conflicts with
[implementation-report.md](implementation-report.md) or the
[top-level README](../README.md), those are current.

Practical descriptions of each experiment and the commands that run it live in
[../experiments/](../experiments/), not here.
