# TekLager OpenWrt image builder

Build TekLager access-point images for **YunCore AX820 and AX880** with the
checksum-pinned official OpenWrt ImageBuilder. The scripts build locally and
never connect to or flash a device.

| Device | Target | OpenWrt | Validation status |
| --- | --- | --- | --- |
| AX820 | ramips/mt7621 | 25.12.7 | Build/image validation; hardware testing pending |
| AX880 | qualcommax/ipq807x | 25.12.7 | Standard package/configuration set tested on four APs with settings retained |

AX820 and AX880 images are **not interchangeable**. These are bridged AP images:
both Ethernet ports are on the LAN bridge; another router supplies DHCP and
routing. DHCP, IPv6 DHCP and firewall services are disabled. They are not
configured to serve as an internet-facing router.

## Build in two commands

On a Linux x86_64 host, install ImageBuilder prerequisites. For Debian/Ubuntu:

```sh
sudo apt-get update
sudo apt-get install build-essential clang flex bison g++ gawk gcc-multilib \
  g++-multilib gettext git libncurses-dev libssl-dev python3 python3-setuptools \
  rsync swig unzip zlib1g-dev file wget curl zstd tar util-linux
```

Run the build as a regular user:

```sh
git clone https://github.com/teklager/openwrt-tools.git
cd openwrt-tools
./build.sh ax820
# or: ./build.sh ax880
```

Allow several GB of free disk space. Internet access is required for downloads
and package feeds. The ImageBuilder checks additional host prerequisites.

Firmware is written to `dist/<model>/<version>/<build-id>/`. A successful build
ends with `PASS` and creates `SHA256SUMS`, `validation.txt`, image metadata,
package manifest, build log and copies of the input configuration. To check files:

```sh
cd dist/ax820/25.12.7/<build-id>
sha256sum -c SHA256SUMS
```

Each build uses a fresh directory. Failed builds remain for diagnosis; no old
firmware is overwritten. The cached ImageBuilder is checksum-verified on every
run. Package feed contents can change, so this is a recorded, repeatable process,
not a promise of byte-identical rebuilds at different times.

## Customize

Edit `devices/<model>/files/` before building. Add packages by name:

```sh
EXTRA_PACKAGES='adguardhome luci-app-adguardhome' ./build.sh ax880
```

The standard image does not include device-specific extras. A sysupgrade does not
automatically reinstall your manually installed packages: compare your installed
package list with the image manifest before flashing.

The committed overlay contains **public factory setup defaults**, not device
backups. If you put private settings into it, those settings will be embedded in
your firmware and copied into the build output. Do not upload private overlays,
backups, SSH host keys, signing keys or complete build directories.

## Factory setup defaults

| Setting | AX820 | AX880 |
| --- | --- | --- |
| Management IP | 192.168.1.3 | 192.168.1.4 |
| Username | root | root |
| Initial administrator password | empty | empty |
| Wi-Fi names | TekLager-AX820-2.4 / TekLager-AX820-5.0 | TekLager-AX880-2.4 / TekLager-AX880-5.0 |
| Initial Wi-Fi password | See device overlay / setup guide | See device overlay / setup guide |
| Regulatory country | SE, both radios | SE, both radios |
| Wi-Fi security | 2.4 GHz WPA3; 5 GHz WPA2 | WPA3, both bands |

Configure a new/reset unit on an isolated wired connection. Set your own
administrator and Wi-Fi passwords and choose the correct country and a unique
management address before normal use. Configure one new AP at a time.

These defaults apply after installation/reset. A configuration-preserving
upgrade normally retains the device's existing settings instead.

## Upgrade an existing device

1. Confirm the exact model with `ubus call system board` and record the current
   version, packages and configuration. Keep wired management and a recovery
   method available.
2. Save `sysupgrade -b /tmp/config-before.tar.gz` and copy it off the device.
3. Transfer only the matching `*-sysupgrade.bin` to `/tmp/` on the AP; compare its
   SHA256 with the build output.
4. Run `sysupgrade -T /tmp/<image>` on the AP. Stop on any compatibility failure.
   Do not bypass a failed check with `-F`.
5. Follow the model-specific guide for the actual upgrade and configuration
   retention. Wait for reboot without interrupting power.
6. Verify both radios, wired ports, management access, client DHCP/DNS/internet,
   logs and performance. Verify persistence after another reboot.

### AX820 compatibility and hardware notes

The image declares **configuration compatibility 1.1 (DSA)**. Older swconfig
configurations cannot be blindly retained. A backup does not make incompatible
network configuration compatible; identify the installed configuration version
and follow a deliberate migration/recovery procedure. This repository does not
provide an automatic swconfig-to-DSA migration or force-flash instructions.

The existing TekLager AX820 workaround disables LAN Ethernet Energy Efficient
Ethernet using `ethtool`. Its first-boot setup enables `eee-fix`; the service waits
for the LAN interface before applying the setting. The existing LED-service
workaround is also retained. Test link stability, negotiated speed and LEDs on
real hardware, including after a network reload and a reboot.

This update additionally sets the factory LAN DNS server to its gateway
(192.168.1.1); change both to match your network. Hardware validation of this
AX820 release is still pending. Do not describe a successful build as a tested
hardware release.

### AX880 validation scope

The standard 25.12.7 firmware was tested on four AX880 APs with their existing
configurations retained. This verifies the upgrade path and basic operation; it
does not validate all reset defaults, every client, maximum throughput or
long-term reliability. A rebuild from this repository has its own checksum and
requires validation before rollout.

## Update the OpenWrt version

Change `VERSION` and `BUILDER_SHA256` together in the device's `release.conf`, using
the official target download directory. Confirm profile, packages, image format
and compatibility metadata. Build and validate again before publishing.

- [Official AX820 target downloads](https://downloads.openwrt.org/releases/25.12.7/targets/ramips/mt7621/)
- [Official AX880 target downloads](https://downloads.openwrt.org/releases/25.12.7/targets/qualcommax/ipq807x/)
- [AX820 setup](https://teklager.se/en/ax820/)
- [AX880 setup](https://teklager.se/en/ax880/)
- [AX820 upgrade and recovery](https://teklager.se/en/knowledge-base/teklager-access-point-troubleshooting-and-recovery/)
- [AX880 upgrade and recovery](https://teklager.se/en/knowledge-base/teklager-ax880-access-point-troubleshooting-and-recovery/)

## Source and licenses

The build scripts and configuration overlays are licensed under GPL-2.0-only;
see [LICENSE](LICENSE).

This repository contains build scripts and configuration overlays. OpenWrt,
ImageBuilder and packages are downloaded from their upstream repositories and
retain their own licenses. Package manifests in each output identify the included
software. This repository does not contain OpenWrt's full source or package
sources; obtain those from the matching upstream release and feeds when needed.
