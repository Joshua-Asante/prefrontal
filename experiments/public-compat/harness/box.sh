#!/bin/bash
# box.sh <box dir> <relay dir> <base64 command> <seconds>: run a command that sees only the box dir
# (at its own path), the relay's socket and the system's programs. Its one way out is the relay, at
# http://127.0.0.1:8817. Every process it starts ends with it. 124 means timeout.
B="$(readlink -f "$1")" || exit 125
R="$(readlink -f "$2")" || exit 125
H="$(dirname "$(readlink -f "$0")")"
[ -d "$B" ] && [ -d "$R" ] || exit 125
# An empty environment, since a process can read what another one in the box was started with.
exec env -i PATH=/usr/sbin:/usr/bin:/sbin:/bin HOME=/ LANG=C.UTF-8 unshare -rmnpf --propagation private --mount-proc \
  python3 -I "$H/seal.py" bash -c '
set -e
box="$1"
mount --bind "$box" /srv
mount -t tmpfs tmpfs /opt
mkdir /opt/relay /opt/bridge
mount --bind "$2" /opt/relay
cp "$5/bridge.py" /opt/bridge/
# Only the plain devices, since those of WSL reach Windows.
mkdir /opt/dev
mount -t tmpfs -o mode=755 tmpfs /opt/dev
for d in null zero full random urandom tty; do touch "/opt/dev/$d"; mount --bind "/dev/$d" "/opt/dev/$d"; done
for d in fd:fd stdin:fd/0 stdout:fd/1 stderr:fd/2; do ln -s "/proc/self/${d#*:}" "/opt/dev/${d%%:*}"; done
mkdir -m 1777 /opt/dev/shm
mount --rbind /opt/dev /dev
for d in /mnt /home /root /run /tmp /media; do mount -t tmpfs -o mode=1777 tmpfs "$d"; done
mkdir -p "$box"
mount --bind /srv "$box"
mount -t tmpfs tmpfs /srv
python3 /opt/bridge/bridge.py /opt/relay/relay.sock 8817 </dev/null >/dev/null 2>&1 &
cd "$box"
# An ordinary user again, with no way to undo the mounts above.
exec unshare -U --map-user=1000 --map-group=1000 timeout -k 5 "$4" \
  setpriv --no-new-privs bash -c "$(echo "$3" | base64 -d)"
' _ "$B" "$R" "$3" "$4" "$H"
