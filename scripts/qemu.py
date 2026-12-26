#!/usr/bin/env python3
"""Espressif's QEMU, the version this project is tested with, in ~/.cache/etere-diy. Prints where it is.

The one ESP-IDF 5.5 installs (April 2026) stops an ESP32-S3 before app_main: it lacks a piece of its clock.
"""
import hashlib
import platform
import sys
import tarfile
import urllib.request
from pathlib import Path

VERSION = "20261109"
HOSTS = {("Darwin", "arm64"): "aarch64-apple-darwin", ("Darwin", "x86_64"): "x86_64-apple-darwin", ("Linux", "x86_64"): "x86_64-linux-gnu",
         ("Linux", "aarch64"): "aarch64-linux-gnu"}
SHA256 = {
    ("riscv32", "aarch64-apple-darwin"): "18b6b9dc75463abce3a2f4c41feb93cc3c400938ced7d60e2cd7634622e250d7",
    ("riscv32", "aarch64-linux-gnu"): "4038e03d6e312b2372106516855a2c72eda02b49f6480917c55e56e04d958781",
    ("riscv32", "x86_64-apple-darwin"): "9c5b23881f68b74138a40e687e3d1acb31f7907e5ff9b2f2ee28e5e3f963ef9e",
    ("riscv32", "x86_64-linux-gnu"): "afa59465495295b8aa4f804768983fa30b0bbf33d0f68a047f9caa436b9164c0",
    ("xtensa", "aarch64-apple-darwin"): "35d0b68908c90697f997543e0c604d4462b46abff7c4bcb07ba513dcc300c792",
    ("xtensa", "aarch64-linux-gnu"): "dad4a8f44b5649b1f110963d479a77edb0ad2484cde79403e3a19c50efdd5281",
    ("xtensa", "x86_64-apple-darwin"): "f0d0e055fb4e190cc2c652f0591f74ea00e543acd7b88cde7e34d24f51f87d11",
    ("xtensa", "x86_64-linux-gnu"): "fbc3bffa9fa71192847969a627a584aabe2e86d85bed4902a096ff06c2b8a815",
}


def find(cpu):
    """`xtensa` or `riscv32`."""
    host = HOSTS[platform.system(), platform.machine()]
    home = Path.home() / ".cache/etere-diy" / f"qemu-{cpu}-{VERSION}"
    program = home / f"qemu/bin/qemu-system-{cpu}"
    if program.exists():
        return program
    name = f"qemu-{cpu}-softmmu-esp_develop_9.2.2_{VERSION}-{host}.tar.xz"
    data = urllib.request.urlopen(f"https://github.com/espressif/qemu/releases/download/esp-develop-9.2.2-{VERSION}/{name}", timeout=120).read()
    if hashlib.sha256(data).hexdigest() != SHA256[cpu, host]:
        sys.exit(f"{name}: not the file it should be")
    home.mkdir(parents=True, exist_ok=True)
    archive = home / name
    archive.write_bytes(data)
    with tarfile.open(archive) as t:
        t.extractall(home, filter="data")
    archive.unlink()
    return program


if __name__ == "__main__":
    print(find(sys.argv[1]))
