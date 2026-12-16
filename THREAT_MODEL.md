# Threat Model — talos-dgx-spark

## System Boundary

`talos-dgx-spark` validates Talos Linux kernel/initramfs artifacts, BootTarget manifests, and kernel command lines, and launches isolated `qemu-system-aarch64` guest VMs against local kernel and initrd files. It does not require cluster credentials, private signing keys, or production network access for verification or CI.

## Trust Zones & Threats (STRIDE)

| Threat | Surface | Mitigation | Verification Gate |
| --- | --- | --- | --- |
| **Tampering / Supply Chain** | Third-party Python deps, upstream kernel commits, and Talos extensions | Committed `uv.lock`, pinned commit SHA in `kernel/talos-dgx-kernel.lock.json`, and post-build `verify-bundle` inspection of `extensions.yaml` + firmware | `lockfile_check`, `verify-bundle`, `component_tests` |
| **Untrusted Archive Parsing** | Malformed or truncated cpio initramfs byte streams passed to `inspect_initrd_cpio` | Bounds-checked pure-Python `070701` parser with zero disk extraction and Hypothesis binary fuzz tests | `fuzz_tests`, `property_based_tests` |
| **Unsafe Kernel Boot Args** | Accidental `iommu.passthrough=1` (breaks GB10 `RmInitAdapter`) or missing `transparent_hugepage=never` on 64K | Explicit required + forbidden token checks in `validate_cmdline`, `verify-manifest`, and QEMU serial log evaluation | `unit_tests`, `regression_tests`, `qemu-test` |
| **Broken Extension ABI** | Including `siderolabs/iscsi-tools:v0.2.0` (`libcrypto.so.4`) against Talos `v1.14.8` OpenSSL 3 | Forbidden-extension guard in `OPEN_64K_PROFILE` + fatal shared-library scan in QEMU serial log evaluator | `regression_tests`, `verify-bundle`, `qemu-test` |
| **Information Disclosure** | Leaking module signing private keys, LAN IPs, or hardware MACs into a public open-source repository | Private key passed only via external `MODULE_SIGNING_KEY` path; all manifests use explicit placeholders; secret scanning via `factory-gate` | `secret_scanning`, `pre-commit` |
| **Runaway Guest Subprocess** | Hanging `qemu-system-aarch64` process during CI or local testing | Non-interactive `stdin=DEVNULL`, strict monotonic wall-clock timeout, deterministic `SIGTERM -> SIGKILL` teardown in `finally` | `qemu_harness.run_qemu_boot_test` |

## Residual Risk & Review Cadence

Update this threat model whenever `talos-dgx-spark` adds artifact publishing credentials, Ed25519 manifest signing routines, or automated bare-metal deployment hooks.
