# Validation record — 2026-12-27

Both `./build.sh ax820` and `./build.sh ax880` completed successfully against
OpenWrt 25.12.7 using the shared public workflow.

Checks cover the pinned ImageBuilder checksum, board/target/version metadata,
configuration compatibility version, kernel presence (including uImage header
and payload CRCs on AX820), embedded SquashFS release and overlay, required
packages, and disabled routing/DHCP services. Output SHA256 manifests are
produced for independent download verification.

AX820 factory-default changes from the previous workspace build:

- Set LAN DNS to the default gateway, 192.168.1.1.
- Correct UCI value quoting in the preserved LED-service workaround.
- Keep the existing LAN EEE workaround and required ethtool package.

AX820 hardware validation is pending. No device was flashed as part of this
build-tool preparation. The AX880 standard package/configuration set was tested
on four APs with settings retained, as described in README.md; new rebuilds still
need validation. Neither result is a maximum-throughput or long-term test.
