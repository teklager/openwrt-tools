#!/usr/bin/env python3
"""Validate built firmware without executing any target binaries."""
import json
from pathlib import Path
import struct
import subprocess
import sys
import tarfile
import tempfile
import zlib


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def verify(builder, output, version, board, target, profile, image_format, compatibility, packages):
    images = list(output.glob('*' + profile + '-squashfs-sysupgrade.bin'))
    require(len(images) == 1, 'Expected exactly one sysupgrade image for ' + profile)
    tools = builder / 'staging_dir/host/bin'
    with tempfile.TemporaryDirectory() as temporary:
        temporary = Path(temporary)
        metadata = temporary / 'metadata.json'
        subprocess.run([tools / 'fwtool', '-i', metadata, images[0]], check=True)
        info = json.loads(metadata.read_text())
        supported = info.get('new_supported_devices', info.get('supported_devices', []))
        require(board in supported, 'Wrong supported device')
        require(info['version']['version'] == version, 'Wrong OpenWrt version')
        require(info['version']['target'] == target, 'Wrong target')
        require(info.get('compat_version', '1.0') == compatibility, 'Unexpected image compatibility version')
        squashfs = temporary / 'root.squashfs'
        if image_format == 'tar':
            with tarfile.open(images[0]) as archive:
                prefix = 'sysupgrade-' + profile + '/'
                root = archive.extractfile(prefix + 'root')
                require(root is not None, 'Missing root filesystem')
                squashfs.write_bytes(root.read())
                require(archive.getmember(prefix + 'kernel').size > 0, 'Missing kernel')
        elif image_format == 'uimage':
            payload = images[0].read_bytes()
            require(payload[:4] == bytes.fromhex('27051956'), 'Missing uImage kernel header')
            kernel_size = struct.unpack('>I', payload[12:16])[0]
            require(kernel_size > 0 and kernel_size + 64 < len(payload), 'Invalid kernel size')
            header = bytearray(payload[:64])
            header[4:8] = bytes(4)
            require(zlib.crc32(header) == struct.unpack('>I', payload[4:8])[0], 'Kernel header CRC mismatch')
            kernel = payload[64:64 + kernel_size]
            require(zlib.crc32(kernel) == struct.unpack('>I', payload[24:28])[0], 'Kernel CRC mismatch')
            root_offset = 64 + kernel_size
            require(payload[root_offset:root_offset + 4] == b'hsqs', 'Missing SquashFS after kernel')
            squashfs.write_bytes(payload[root_offset:])
        else:
            raise SystemExit('Unknown image format')

        def cat(path):
            return subprocess.check_output([tools / 'unsquashfs4', '-cat', squashfs, path])

        require(f"DISTRIB_RELEASE='{version}'".encode() in cat('etc/openwrt_release'), 'Root filesystem release mismatch')
        for source in (output / 'files').rglob('*'):
            if source.is_file():
                relative = source.relative_to(output / 'files')
                require(cat(str(relative)) == source.read_bytes(), 'Overlay mismatch: ' + str(relative))
        startup = subprocess.check_output([tools / 'unsquashfs4', '-ls', squashfs, 'etc/rc.d'], text=True)
        for service in ('firewall', 'odhcpd', 'dnsmasq'):
            require(not any(Path(line).name.startswith('S') and line.endswith(service)
                            for line in startup.splitlines()), service + ' starts at boot')
        manifests = list(output.glob('*.manifest'))
        require(len(manifests) == 1, 'Expected exactly one package manifest')
        installed = {line.split()[0] for line in manifests[0].read_text().splitlines() if line.strip()}
        for package in packages.split():
            require(package in installed, 'Missing package: ' + package)
        if board == 'yuncore,ax820':
            require(b"option compat_version '1.1'" in cat('etc/config/system'), 'Missing DSA compatibility default')
            require(b'eee-fix enable' in cat('etc/uci-defaults/99-eee-fix-enable'), 'Missing EEE fix activation')
        (output / 'image-metadata.json').write_text(json.dumps(info, indent=2) + '\n')
    print('PASS: image metadata, compatibility, kernel, release, overlay, AP services and packages')


if __name__ == '__main__':
    if len(sys.argv) != 10:
        raise SystemExit('Usage: verify-image.py BUILDER OUTPUT VERSION BOARD TARGET PROFILE FORMAT COMPAT PACKAGES')
    verify(Path(sys.argv[1]), Path(sys.argv[2]), *sys.argv[3:])
