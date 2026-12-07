# data — raw per-repetition datasets

The archives here are the measurement record: every per-run CSV and log the
sweeps wrote, exactly as they were written. They are the evidence behind the
aggregates in [`../results/`](../results/) and the plots in
[`../figures/`](../figures/).

They are stored compressed because the uncompressed tree is about 136 MB across
some 19,000 small files, which is unpleasant to clone and unpleasant to browse.
Compressed it is 19 MB with no loss.

| Archive | Contents | Runs | Files | Size |
|---|---|---|---|---|
| `raw-loopback-e2.tar.gz` | `e2a/`, `e2b/`, `e2c/` at 10, 30 and 60 patients (120 runs each); `e2d/` at 60 patients only (40 runs) | 400 | 15,860 | 16 MB |
| `raw-gns3-e2.tar.gz` | `e2a/`, `e2b/` — GNS3 E2 at 10 patients | 80 | 1,548 | 1.1 MB |
| `raw-gns3-e6.tar.gz` | `e6a/`, `e6b/` — GNS3 E6 at 10 patients | 80 | 1,978 | 2.2 MB |

Every entry is 4 conditions × 10 repetitions per scale. `e2d` is the early-flood
variant and was only ever run at 60 patients, which is where the efficacy effect
is measured.

`CHECKSUMS.sha256` covers all three. Verify before use:

```bash
cd data && sha256sum -c CHECKSUMS.sha256
```

## Layout inside an archive

Each archive unpacks to one directory per sub-experiment, then one per
condition, scale and repetition — `<exp>/<condition>/s<scale>/r<rep>/`, where
`<condition>` is `baseline`, `mitig`, `attack` or `attack_mitig`.

**E2, both environments:**

```
sent_bed-N.csv    one row per reading published, per patient
recv.csv          one row per reading received by the collector
broker.csv        the broker's CPU and RSS, sampled by PID
attack.csv        the attack stimulus's own record of what it attempted
broker.log        Mosquitto's own log
```

The GNS3 E2 runs add `DONE` (written last — its absence means the run did not
finish, and the sweep retries it) and the per-component logs `patient.log`,
`collector.log`, `monitor.log` and `attack_run.log`. The loopback runs predate
the validity-checking sweep driver and have neither.

**E6, GNS3:**

```
hl7_sent.csv            one row per HL7 message the gateway sent
hl7_recv.csv            one row per message the listener accepted
hl7_recv_rejects.csv    one row per message the listener refused, with the reason
tamper.csv              the forger's record of each attempt (E6a)
hl7_listener_stat.csv   listener connection counts, including the peak
hl7_gateway_stat.csv    gateway delivery counters
listener_resource.csv   listener CPU and RSS, sampled by PID
sent_bed-N.csv          the ward-side readings that fed the gateway
DONE, and listener.log, gateway.log, attack.log, broker.log,
patient.log, monitor.log
```

## Re-deriving the aggregates

The analysers read these directories, so the published summaries can be
reproduced without re-running a sweep. Unpack into the directory the analyser
expects, then run it:

```bash
# GNS3 E2
mkdir -p scripts/plane-b/results-gns3
tar -xzf data/raw-gns3-e2.tar.gz -C scripts/plane-b/results-gns3
python3 scripts/plane-b/analyze_gns3.py e2

# GNS3 E6
mkdir -p scripts/plane-c/results-gns3
tar -xzf data/raw-gns3-e6.tar.gz -C scripts/plane-c/results-gns3
python3 scripts/plane-b/analyze_gns3.py e6

# Loopback E2
mkdir -p scripts/plane-b/results
tar -xzf data/raw-loopback-e2.tar.gz -C scripts/plane-b/results
python3 scripts/plane-b/analyze.py
```

Those unpack targets are in `.gitignore`: the archives here are the versioned
form of the data, and the analysers' working directories are not. The
clock-correction step also needs the clock logs, which stay with the harness
because `analyze_gns3.py` resolves them relative to each plane's directory:
[`scripts/plane-b/gns3_clock_e2.csv`](../scripts/plane-b/gns3_clock_e2.csv) and
[`scripts/plane-c/gns3_clock_e6.csv`](../scripts/plane-c/gns3_clock_e6.csv).

## What is not here, and why

- **Loopback E6 raw data.** The 80-run loopback E6 sweep was carried out inside
  WSL and only its aggregate was copied to the Windows tree before the loopback
  harness was retired. The per-run files were not preserved, so
  [`../results/loopback/e6_summary.csv`](../results/loopback/e6_summary.csv) is
  the complete record for that sweep. The GNS3 E6 raw data, which is the
  current result, is here in full.
- **B→C boundary raw data.** Likewise: the boundary run is preliminary at 3
  repetitions and only
  [`../results/loopback/bc_summary.csv`](../results/loopback/bc_summary.csv)
  survives.
- **TLS material.** Private keys and certificates are never versioned. Each
  plane's `certs/make-certs.sh` regenerates them.
- **The `noconnect/` and `distributed/` runs.** These are small diagnostic runs
  whose output is entirely aggregate; it is kept uncompressed under
  [`../results/loopback/`](../results/loopback/).
