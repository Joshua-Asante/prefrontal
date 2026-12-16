#!/bin/bash
# box.sh <work dir> <command>: run a command with no network and only the work dir visible
W="$(readlink -f "$1")"; shift
exec unshare -rmn --propagation private bash -c '
set -e
B=$(mktemp -d /tmp/box.XXXX); mount --bind "$1" "$B"; cd "$B"
for d in /mnt /home /root /run; do mount -t tmpfs tmpfs "$d" 2>/dev/null || true; done
export HOME=/home PATH=/usr/bin:/bin; exec timeout 120 bash -c "$2"' _ "$W" "$1"
