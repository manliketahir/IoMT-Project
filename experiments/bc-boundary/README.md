# Ward → clinical boundary run

**Planes B → C.** An end-to-end measurement across the boundary: a patient
publishes to the ward broker, an adapter carries the reading across, and a stub
clinical consumer receives it. It measures delivery and latency all the way to
the clinical side, which the E2 analysis cannot — E2 stops at the broker.

> **Preliminary.** 3 repetitions, where the completed experiments use 10. The
> confidence intervals overlap, so this supports **no claim in either
> direction**. It is published because the measurement path and the boundary
> are real and working, not because the numbers settle anything.

## What it compares

| Posture | End-to-end PDR | End-to-end (ms) | Ward leg | Bridge leg |
|---|---|---|---|---|
| plain | 1.00 | 0.493 | 0.400 | 0.091 |
| hardened | 1.00 | 0.491 | 0.400 | 0.089 |

Two postures — the plain broker, and the hardened one (connection cap, mutual
TLS, per-topic ACL) — with latency split into the ward leg (patient → broker →
adapter) and the bridge leg (adapter → clinical consumer), so a cost can be
attributed to the hop that incurs it.

## What it is not

The clinical consumer here is
[`clinical_stub.py`](../../scripts/plane-b/src/clinical_stub.py), not OpenICE
over DDS. This run establishes the boundary and the measurement path and says
nothing about clinical middleware. The real clinical plane is
[E6](../e6-clinical-hl7/), which replaces the stub with an HL7 v2 listener
reached over MLLP.

## Running it

```bash
cd scripts/plane-b
python3 run_bc.py --posture plain     --scale 30 --rep 1 --duration 60
python3 run_bc.py --posture hardened  --scale 30 --rep 1 --duration 60
python3 analyze_bc.py
```

## Code

| | |
|---|---|
| Components | [`adapter.py`](../../scripts/plane-b/src/adapter.py) (the B→C bridge, stub form), [`clinical_stub.py`](../../scripts/plane-b/src/clinical_stub.py) (the consumer) |
| Orchestration | [`run_bc.py`](../../scripts/plane-b/run_bc.py) |
| Analysis | [`analyze_bc.py`](../../scripts/plane-b/analyze_bc.py) |
| Results | [`results/loopback/bc_summary.csv`](../../results/loopback/bc_summary.csv) |

The raw per-run data for this run was not preserved; the summary is the
complete record. See [data/README.md](../../data/README.md).

## Next step

Take it from 3 repetitions to 10, across the **E6** topology, which now provides
a real routed boundary between a ward segment and a clinical one rather than a
loopback stand-in. That is item 2 of the future work in the top-level
[README](../../README.md#future-work).
