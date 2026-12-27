#!/bin/bash
# box.sh <work dir> <tools dir> <base64 command> [seconds]: run a command with no network, seeing
# only the work dir (as /srv), the tools (read-only) and the system's programs. 124 means timeout.
W="$(readlink -f "$1")" || exit 125
T="$(readlink -f "$2")" || exit 125
[ -d "$W" ] && [ -d "$T" ] || exit 125
exec unshare -rmn --propagation private bash -c '
set -e
mount --bind "$1" /srv
mount -t tmpfs tmpfs /opt
mkdir /opt/tools
mount --bind "$2" /opt/tools
mount -o remount,bind,ro /opt/tools
for d in /mnt /home /root /run /tmp /media; do mount -t tmpfs tmpfs "$d"; done
cd /srv
mkdir /tmp/bin && ln -s /usr/bin/python3 /tmp/bin/python
export HOME=/tmp PATH=/tmp/bin:/opt/tools/pwsh:/usr/bin:/bin LANG=C.UTF-8 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH=/opt/tools/py PSModulePath=/opt/tools/Modules POWERSHELL_TELEMETRY_OPTOUT=1
unset WSL_INTEROP WSLENV WSL_DISTRO_NAME
# Dropping every capability stops the command from undoing the mounts above.
exec timeout -k 5 "$4" setpriv --bounding-set=-all --inh-caps=-all --no-new-privs bash -c "$(echo "$3" | base64 -d)"
' _ "$W" "$T" "$3" "${4:-120}"
