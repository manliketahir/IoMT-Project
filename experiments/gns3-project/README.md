# The GNS3 project

`CoEIA-IoMT.gns3` is the saved GNS3 project that defines both emulated
networks. It is the file GNS3 itself loads, and it is what
[`gns3_build_e2.py`](../../scripts/plane-b/gns3_build_e2.py) and
[`gns3_build_e6.py`](../../scripts/plane-c/gns3_build_e6.py) produce through the
controller's REST API.

It holds **31 nodes, 29 links and 6 drawings** — the two experiments' topologies
side by side on one canvas, in separate labelled segments, so they can be seen
and run independently.

| Segment | Network | Nodes |
|---|---|---|
| E2, plane B — ward | `10.0.0.0/24` | `broker` .10, `collector` .20, `attacker` .100, `patient-1`–`10` .101–.110, `ward-sw` |
| E6, plane B — ward | `10.0.6.0/24` | `e6-broker` .10, `e6-patient-1`–`10` .101–.110, `e6-ward-sw` |
| E6 boundary | — | `e6-router`, one interface in each segment: `10.0.6.1` and `10.0.7.1` |
| E6, plane C — clinical | `10.0.7.0/24` | `e6-listener` .10, `e6-gateway` .20, `e6-attacker` .100, `e6-clin-sw` |

Every node is a Docker container with its own address on emulated Ethernet. The
switches are plain learning switches — Open vSwitch and an SDN controller are
not yet stood up, which is why E3 and E5 cannot run.

## Using it

**To import the topology**, copy this file into a GNS3 project directory and
open it. The node images must already exist on the GNS3 VM:

```bash
cd ~/testbed && docker build -t iomt-node:1.0 .    # E2 nodes
cd ~/plane-c && docker build -t iomt-node:1.1 .    # E6 nodes (1.0 + plane-c + hl7apy)
```

**To build it from scratch instead**, run the two build scripts against a
running controller on `127.0.0.1:3080`. Both are idempotent: they reuse
templates, nodes, links and drawings by name and only rewrite the static
address files.

```bash
python scripts/plane-b/gns3_build_e2.py
python scripts/plane-c/gns3_build_e6.py
```

Re-run them after replacing the GNS3 VM. The per-node
`/etc/network/interfaces` files live on the VM's disk, not in the controller's
copy of the project, so a fresh VM has the topology but not the addressing
until the build scripts write it back.

## It is also the source for the topology figures

[`scripts/figures/make_topology_figures.py`](../../scripts/figures/make_topology_figures.py)
reads this file — node positions, links, and the segment rectangles and their
captions — and renders
[`figures/topology-e2-gns3.*`](../../figures/) and
[`figures/topology-e6-gns3.*`](../../figures/). The figures therefore show the
topology that actually ran, and they regenerate identically from a clean clone.

## A note on what is inside

The file records container IDs and console port numbers from the machine it was
built on. They are ephemeral: GNS3 reassigns them when the nodes are recreated,
and they carry no credentials. The GNS3 controller's own username and password
are not in this file — the build scripts read them from
`%APPDATA%\GNS3\2.2\gns3_server.ini`, which is not part of this repository.
