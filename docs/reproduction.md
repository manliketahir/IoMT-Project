# Reproduction and deployment

Three ways to reproduce this work, in increasing order of effort. Pick the one
that matches what you need.

| | What you get | What you need | Time |
|---|---|---|---|
| [1. Figures from committed results](#1-figures-from-the-committed-results) | Every figure in the repository | Python 3 + matplotlib | seconds |
| [2. Analysis from the archived raw data](#2-analysis-from-the-archived-raw-data) | Every published summary, recomputed from the per-run measurements | Python 3 + the scientific stack | minutes |
| [3. The full testbed](#3-the-full-testbed-on-gns3) | New measurements | GNS3 2.2, a GNS3 VM, Docker | hours |

Path 2 is the one that checks the results. Path 3 is the one that produces new
ones.

---

## 1. Figures from the committed results

No testbed, no raw data. These three scripts read only files already in the
repository.

```bash
pip install matplotlib numpy
python scripts/figures/make_topology_figures.py      # figures/topology-*.*
python scripts/figures/plot_e6.py                    # figures/{gns3,loopback}/e6*.png
bash   scripts/figures/build_architecture.sh         # figures/architecture.*
```

The topology figures are rendered from
[`experiments/gns3-project/CoEIA-IoMT.gns3`](../experiments/gns3-project/CoEIA-IoMT.gns3),
the same project file GNS3 loads. The E6 plots are rendered from the summaries
in [`results/`](../results/).

The architecture figure is the exception: its source is
[`scripts/figures/architecture.tex`](../scripts/figures/architecture.tex), the
progress report's Figure 1 extracted verbatim, so building it needs a LaTeX
distribution with TikZ (`arrows.meta`, `fit`, `backgrounds`) and `pdftocairo`.
The rendered PNG and SVG are committed, so you only need this if you change the
diagram — and if you do, change it in the report too.

The E2 plots come from the analysers rather than a standalone script, so they
need path 2.

---

## 2. Analysis from the archived raw data

This recomputes every published number from the per-run measurements.

### Requirements

Python 3.10 or newer, and:

```
numpy>=1.24.0   scipy>=1.10.0   matplotlib>=3.7.0
```

`pip install -r scripts/plane-b/requirements.txt` installs those plus
`paho-mqtt`, `psutil` and `hl7apy`, which only the testbed itself needs.

### Verify the archives first

```bash
cd data && sha256sum -c CHECKSUMS.sha256 && cd ..
```

### Unpack and analyse

Each analyser reads the working directory its harness writes to, so unpack
there. Those directories are in `.gitignore`: the archives are the versioned
form of the data.

```bash
# GNS3 E2 -> results/gns3/e2_summary*.csv and figures/gns3/e2*.png
mkdir -p scripts/plane-b/results-gns3
tar -xzf data/raw-gns3-e2.tar.gz -C scripts/plane-b/results-gns3
python3 scripts/plane-b/analyze_gns3.py e2

# GNS3 E6 -> results/gns3/e6_summary*.csv
mkdir -p scripts/plane-c/results-gns3
tar -xzf data/raw-gns3-e6.tar.gz -C scripts/plane-c/results-gns3
python3 scripts/plane-b/analyze_gns3.py e6

# Loopback E2 -> results/loopback/e2_summary.csv and figures/loopback/e2*.png
mkdir -p scripts/plane-b/results
tar -xzf data/raw-loopback-e2.tar.gz -C scripts/plane-b/results
python3 scripts/plane-b/analyze.py
```

The analysers write into the harness tree (`results/`, `results-gns3/`). The
copies under [`results/`](../results/) and [`figures/`](../figures/) are those
outputs, moved to where this repository publishes them; compare rather than
overwrite.

### What you should get

The GNS3 analyser also applies the clock correction, reading the clock log that
was recorded during each sweep
([`scripts/plane-b/gns3_clock_e2.csv`](../scripts/plane-b/gns3_clock_e2.csv),
[`scripts/plane-c/gns3_clock_e6.csv`](../scripts/plane-c/gns3_clock_e6.csv)). It
should report a factor of **0.900**, stable to about ±0.0002. The
`*_clock_corrected.csv` files carry both the measured and the corrected
latencies.

Bootstrap confidence intervals are resampled, so the CI bounds may differ in the
last digit between runs. Medians, counts, attack outcomes and Mann–Whitney
*p*-values are deterministic and should match exactly.

Two datasets cannot be recomputed, because their raw data was not preserved:
loopback E6 and the B→C boundary run. Their summaries in
[`results/loopback/`](../results/loopback/) are the complete record. See
[data/README.md](../data/README.md#what-is-not-here-and-why).

---

## 3. The full testbed, on GNS3

### Host requirements

- **GNS3 2.2** on Windows, with the **VMware Workstation** GNS3 VM.
  VirtualBox was tried and rejected: on a host where WSL 2 keeps the Windows
  hypervisor on, its GNS3 VM froze for 45–239 s at a time with kernel soft
  lockups, even at 2 vCPUs with nested virtualization off. See
  [gns3-guide.md](gns3-guide.md).
- The GNS3 VM needs Docker (it ships with it) and enough RAM for 15 containers
  per topology. The recorded sweeps ran on a 2-vCPU VM.
- Python 3 on the Windows host, for the topology build scripts.

**Expect a clock correction.** On a host where WSL 2 keeps the hypervisor on,
the VMware GNS3 VM's virtual clock runs at about 0.900 of real time. Measure it
on your own host — log the VM clock against the host clock throughout each
sweep, in the format of
[`gns3_clock_e2.csv`](../scripts/plane-b/gns3_clock_e2.csv) — rather than
assuming this factor. Counts, ratios, attack outcomes and *p*-values are
unaffected; only absolute latencies need it.

### Deployment

1. **Copy the harness into the GNS3 VM.** The layout the scripts expect:

   | Repository | On the VM |
   |---|---|
   | `scripts/plane-b/` | `~/testbed`, with a symlink `~/plane-b → ~/testbed` |
   | `scripts/plane-c/` | `~/plane-c` |

2. **Generate the TLS material.** It is never versioned.

   ```bash
   cd ~/testbed && bash certs/make-certs.sh 10    # CA, server, 10 client certs
   cd ~/plane-c && bash certs/make-certs.sh       # CA, listener, gateway
   ```

3. **Build the node images**, inside the VM so GNS3's Docker daemon has them.
   Order matters — the E6 image is built on the E2 one:

   ```bash
   cd ~/testbed && docker build -t iomt-node:1.0 .
   cd ~/plane-c && docker build -t iomt-node:1.1 .
   ```

   `iomt-node:1.0` is `debian:bookworm-slim` plus Mosquitto, nftables, tcpdump
   and the two Python packages a node needs. `iomt-node:1.1` adds the plane-C
   code and `hl7apy==1.3.5`, pinned to the version the loopback E6 sweep used.
   Analysis libraries stay out of the images: analysis runs on the host.

4. **Build the topologies**, from the Windows host with GNS3 open. Both talk to
   the controller on `127.0.0.1:3080`, reading its credentials from
   `%APPDATA%\GNS3\2.2\gns3_server.ini`. Both are idempotent.

   ```powershell
   python scripts\plane-b\gns3_build_e2.py
   python scripts\plane-c\gns3_build_e6.py
   ```

   Re-run them after replacing the GNS3 VM: the static address files live on the
   VM's disk, not in the controller's copy of the project.

5. **Start the nodes** in GNS3.

### Running a sweep

On the VM. Each sweep is long, so start it detached — `nohup setsid … &`.

```bash
cd ~/testbed && bash sweep_gns3.sh 10 60 e2a e2b       # reps, seconds, experiments
cd ~/plane-c && bash sweep_gns3_e6.sh 10 60 e6a e6b
```

80 runs each, roughly 1.5–2 hours. Both sweeps are built to survive the ways
the first one failed:

- **Resume.** A cell whose directory holds `DONE` is skipped, so a stopped
  sweep is restarted by running the same command again.
- **Retry.** A cell whose data fails the validity checks — a node restarted
  mid-cell, a patient log is truncated, the VM kernel logged a stall, a patient
  went more than 3 s between readings — is moved to `results_invalid/` and
  re-run, up to three attempts.
- **Abort.** If the topology is down, the sweep stops rather than recording 80
  bad runs.

Log the VM clock against the host clock throughout, then copy each `results/`
directory back to the host as `results-gns3/` and run the analysers as in
path 2.

### A single cell

```bash
cd ~/plane-c
E6_RESULTS_DIR=results_demo python3 run_e6.py \
    --exp e6a --condition attack --scale 10 --rep 1 --duration 20
```

`E6_RESULTS_DIR`, and `E2_RESULTS_DIR` in plane B, redirect output to a
throwaway directory, so an ad-hoc run cannot overwrite recorded results.

---

## The retired loopback harness

Kept because it covers what GNS3 has not been run at: E2 at 10, 30 and 60
patients, E2c and E2d at all, and E6 at 30 patients. It needs Python 3,
Mosquitto, OpenSSL and nftables on a Linux host, and was run on Kali under
WSL 2.

```bash
cd scripts/plane-b
bash setup.sh                   # venv, dependencies, a rebuild in one command
source .venv/bin/activate
bash certs/make-certs.sh 60

bash sweep.sh 10 60             # E2a–E2c across 10, 30, 60 patients
bash e2d_early.sh 10 60 60 10   # E2d: reps, seconds, scale, attack lead
python3 analyze.py
```

```bash
cd scripts/plane-c
bash certs/make-certs.sh
bash sweep_e6.sh 10 60 30       # 80 runs, about 90 minutes
python3 analyze_e6.py
```

The per-source rate limit needs root. `sweep.sh` uses `sudo -n`, which never
prompts: without passwordless sudo the rule is simply skipped and E2a runs
cap-only, which changes what the experiment measures. Grant it explicitly:

```bash
echo "$(whoami) ALL=(root) NOPASSWD: /usr/sbin/nft" | sudo tee /etc/sudoers.d/e2a-nft
sudo chmod 440 /etc/sudoers.d/e2a-nft
sudo visudo -c -f /etc/sudoers.d/e2a-nft
```

---

## Line endings

The harness runs on Linux. `.gitattributes` forces LF on every script and
configuration file, because `core.autocrlf` on a Windows checkout otherwise
breaks both bash and Mosquitto. If you edit these files on Windows, keep LF.

## Scope

Every component, attacker and target here is part of the testbed. The attack
scripts generate the stimulus a defence is measured against; they target only
the testbed's own broker and listener, default to the loopback address, and are
meant to be run against your own instance of this environment and nothing else.
