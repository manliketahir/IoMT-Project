# experiments — what each one does, and how it is run

Each experiment pairs one attack with the security control meant to stop it,
and measures the control twice: what it costs when nothing is wrong, and what
it achieves when something is. Nothing is learned or adapted — the controls are
fixed configurations, which is what makes the cost figure meaningful.

| Directory | Experiment | Plane | Status |
|---|---|---|---|
| [`e2-ward-mqtt/`](e2-ward-mqtt/) | **E2** — MQTT ward broker | B | Complete on loopback and GNS3 |
| [`e6-clinical-hl7/`](e6-clinical-hl7/) | **E6** — HL7 v2 clinical listener | C | Complete on loopback and GNS3 |
| [`bc-boundary/`](bc-boundary/) | Ward → clinical boundary | B → C | Preliminary, 3 repetitions |
| [`gns3-project/`](gns3-project/) | The GNS3 project that defines both topologies | — | — |

E1, E3, E4, E5 and E7 are designed but not implemented; each is blocked on
infrastructure that does not exist yet. The top-level
[README](../README.md#status) lists what each needs.

---

## The four-condition design

Every experiment runs the same four cells, and the comparisons between them are
what the experiment reports:

| Condition | Attack | Mitigation | |
|---|---|---|---|
| `baseline` | no | no | the reference |
| `mitig` | no | yes | **cost** = `mitig` − `baseline` |
| `attack` | yes | no | the damage |
| `attack_mitig` | yes | yes | **efficacy** = `attack_mitig` − `attack` |

and **residual risk** = `attack_mitig` − `baseline`: what is still wrong once
the defence is doing its job.

Running `mitig` without an attack is the point of the design. A control that
stops the attack but costs more than the attack would have is not a good
control, and only the `mitig` cell can tell you that.

### Isolating the control

Where a control only bites in the presence of some other constraint, that
constraint is put into **both** attack conditions so the comparison still
measures one thing:

- **E2d.** The broker's connection cap is present in `attack` and
  `attack_mitig`. Only the nftables per-source rate limit is toggled, so
  efficacy isolates the rate limit.
- **E6b.** The listener's bounded global pool (100 slots) is present in both.
  Only the per-peer cap is toggled.

### Choosing the efficacy metric

Delivery is the natural efficacy metric, but it is the right one only when the
attack removes true data. For an integrity attack, which *adds* false data,
legitimate delivery is unaffected and reading efficacy on it would report a
success that never happened. So:

- **E2a, E2b, E2d, E6b** — efficacy on delivery ratio.
- **E6a** — efficacy on the share of forged results accepted and persisted.
  Delivery stays at 1.00 in all four conditions, correctly.

### Statistics

Medians over 10 repetitions, bootstrap 95 % confidence intervals, Mann–Whitney
*U* for cost and efficacy. One implementation
([`../scripts/plane-b/analyze.py`](../scripts/plane-b/analyze.py)) computes all
of it for both planes.

---

## Workflows

### On GNS3 — the current platform

You need GNS3 2.2 with a GNS3 VM (VMware; see
[../docs/gns3-guide.md](../docs/gns3-guide.md) for why not VirtualBox), and the
repository copied into the VM.

1. **Build the node images**, on the GNS3 VM:

   ```bash
   cd ~/testbed && docker build -t iomt-node:1.0 .      # plane-b/Dockerfile
   cd ~/plane-c && docker build -t iomt-node:1.1 .      # plane-c/Dockerfile
   ```

2. **Build the topologies**, on the Windows host with GNS3 open. Both scripts
   are idempotent, and both talk to the controller on `127.0.0.1:3080`:

   ```bash
   python scripts/plane-b/gns3_build_e2.py
   python scripts/plane-c/gns3_build_e6.py
   ```

   Alternatively, open [`gns3-project/CoEIA-IoMT.gns3`](gns3-project/) directly
   in GNS3 — it is the saved project both scripts produce.

3. **Start the nodes** in GNS3, then **run the sweeps** on the VM. Each is
   resumable, so start them detached:

   ```bash
   cd ~/testbed && bash sweep_gns3.sh 10 60 e2a e2b      # reps, seconds, experiments
   cd ~/plane-c && bash sweep_gns3_e6.sh 10 60 e6a e6b
   ```

   A cell that finishes writes `DONE` and is skipped on a re-run. A cell whose
   data fails the validity checks is moved to `results_invalid/` and retried up
   to three times. If the topology goes down, the sweep stops rather than
   recording 80 bad runs.

4. **Log the VM clock** during the sweep — see
   [`../scripts/plane-b/gns3_clock_e2.csv`](../scripts/plane-b/gns3_clock_e2.csv)
   for the format — then copy each `results/` back as `results-gns3/` and
   analyse:

   ```bash
   python3 scripts/plane-b/analyze_gns3.py e2
   python3 scripts/plane-b/analyze_gns3.py e6
   ```

### On loopback — retired

Kept because it covers scales GNS3 has not been run at. Needs Python 3,
Mosquitto, OpenSSL and nftables on a Linux host; it was run on Kali under
WSL 2.

```bash
cd scripts/plane-b
bash setup.sh
source .venv/bin/activate
bash certs/make-certs.sh 60

bash sweep.sh 10 60                 # E2a–E2c across 10, 30, 60 patients
bash e2d_early.sh 10 60 60 10       # E2d: reps, seconds, scale, attack lead
python3 analyze.py                  # writes results/summary.csv and the plots
```

```bash
cd scripts/plane-c
bash certs/make-certs.sh
bash sweep_e6.sh 10 60 30           # 80 runs, about 90 minutes
python3 analyze_e6.py               # writes results/e6_summary.csv
```

### A single cell, for a quick check

```bash
cd scripts/plane-c
E6_RESULTS_DIR=results_demo python3 run_e6.py \
    --exp e6a --condition attack --scale 10 --rep 1 --duration 20
```

`E6_RESULTS_DIR`, and `E2_RESULTS_DIR` in plane B, redirect output to a
throwaway directory so an ad-hoc run cannot overwrite recorded results.

### Without a testbed at all

The archived raw data re-derives every published summary and figure. See
[../data/README.md](../data/README.md#re-deriving-the-aggregates).
