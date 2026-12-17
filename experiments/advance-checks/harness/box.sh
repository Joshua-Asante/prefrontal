#!/bin/bash
# box.sh <work dir> <base64 command> [seconds]: run a command with no network, seeing only the work
# dir (as /srv) and the system's programs. Exit code 124 means it ran out of time.
W="$(readlink -f "$1")" || exit 125
[ -d "$W" ] || exit 125
exec unshare -rmn --propagation private bash -c '
set -e
mount --bind "$1" /srv
for d in /mnt /home /root /run /tmp /opt /media; do mount -t tmpfs tmpfs "$d"; done
cd /srv
mkdir /tmp/bin && ln -s /usr/bin/python3 /tmp/bin/python
export HOME=/tmp PATH=/tmp/bin:/usr/bin:/bin LANG=C.UTF-8 PYTHONDONTWRITEBYTECODE=1
unset WSL_INTEROP WSLENV WSL_DISTRO_NAME
# Dropping every capability stops the command from undoing the mounts above.
exec timeout -k 5 "$3" setpriv --bounding-set=-all --inh-caps=-all --no-new-privs bash -c "$(echo "$2" | base64 -d)"
' _ "$W" "$2" "${3:-120}"
