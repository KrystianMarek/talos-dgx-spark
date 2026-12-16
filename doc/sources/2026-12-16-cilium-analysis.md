# Source Analysis: `cilium/cilium` (`v1.20.5`)

- **Clone path:** `external/cilium` (read-only, local-only)
- **Origin:** `https://github.com/cilium/cilium.git`
- **Pinned ref:** `v1.20.5` (`150121410c147fad575ac5dcbce6de923be69042`)
- **Date:** 2026-12-16

## Why Keep This Clone

Cilium is our CNI on Talos Spark clusters. On `128 GiB` UMA nodes, Cilium's default `bpf-map-dynamic-size-ratio` (`0.0025`) preallocates `~585 MiB/node` of `vmalloc` RAM for CT/NAT maps. Even with `CiliumNodeConfig/spark-bpf-map-sizing`, BPF maps take `156.2 MiB` on `64 KiB` pages vs `~134 MiB` on `4 KiB` pages due to 64K per-CPU slab/page rounding.

## Key Observed Paths

- `pkg/option/config.go` (line `522`: `MapEntriesGlobalDynamicSizeRatioName = "bpf-map-dynamic-size-ratio"`) — Controls dynamic CT/NAT/neighbor map sizing as a fraction of host RAM.
- `pkg/maps/` — Per-CPU and LRU hash map definitions (`ctmap`, `nat`, `lbmap`, `metricsmap`) whose allocation size scales with CPU count (`20` cores on GB10) and kernel page size (`64 KiB`).

## Optimization Leads

1. Measure exact per-map `bpftool map show` / `/proc/vmallocinfo` byte totals under 64K pages in QEMU `spark-sim` (`20` vCPUs) to identify which remaining Cilium maps (e.g., `lbmap`, `metricsmap`, `events`) account for the `156.2 MiB` floor.
2. Evaluate tighter explicit `bpf-lb-map-max` / `bpf-neigh-global-max` caps in `manifests/cilium/cilium-node-config-spark-bpf.yaml` for dedicated inference nodes.

## Related

- [external/readme.md](../../external/readme.md) · [doc/index.md](../index.md)
- [Architecture: Talos Spark 64K Stack](../architecture/talos-spark-64k-stack.md)
