#!/bin/bash
# box.sh <box dir> <relay dir> <base64 command> <seconds>: run a command that sees only the box dir
# (at its own path), the relay's socket and the system's programs. Its one way out is the relay, at
# http://127.0.0.1:8817. Every process it starts ends with it. 124 means timeout.
B="$(readlink -f "$1")" || exit 125
R="$(readlink -f "$2")" || exit 125
H="$(dirname "$(readlink -f "$0")")"
[ -d "$B" ] && [ -d "$R" ] || exit 125
# An empty environment, since a process can read what another one in the box was started with.
exec env -i PATH=/usr/sbin:/usr/bin:/sbin:/bin HOME=/ LANG=C.UTF-8 unshare -rmnpif --propagation private --mount-proc \
  python3 -I "$H/seal.py" bash -c '
set -e
box="$1"
# A new root that holds only what is named here. Nothing else on the machine is in it.
new=/srv
mount -t tmpfs -o mode=755 tmpfs $new
mkdir -p $new/{usr,etc,proc,dev,tmp,run,var,opt/relay,opt/bridge}
for d in bin sbin lib lib32 lib64 libx32; do if [ -L "/$d" ]; then cp -P "/$d" $new/; fi; done
mount --rbind /usr $new/usr
for m in $(cut -d " " -f 5 /proc/self/mountinfo); do  # WSL mounts folders of its own in there
  case "$m" in $new/usr|$new/usr/*) mount -o remount,bind,ro "$m";; esac
done
if [ -d /usr/lib/wsl ]; then mount -t tmpfs -o ro tmpfs $new/usr/lib/wsl; fi  # files of Windows
cp -rP /etc/ld.so.cache /etc/alternatives $new/etc/
echo "dev:x:1000:1000::/:/bin/bash" > $new/etc/passwd
echo "dev:x:1000:" > $new/etc/group
echo "127.0.0.1 localhost" > $new/etc/hosts
mount --rbind /proc $new/proc
for d in null zero full random urandom tty; do touch "$new/dev/$d"; mount --bind "/dev/$d" "$new/dev/$d"; done
for d in fd:fd stdin:fd/0 stdout:fd/1 stderr:fd/2; do ln -s "/proc/self/${d#*:}" "$new/dev/${d%%:*}"; done
mkdir $new/dev/shm
mount -t tmpfs -o mode=1777 tmpfs $new/dev/shm
mount -t tmpfs -o mode=1777 tmpfs $new/tmp
ln -s /tmp $new/var/tmp
mount --bind "$2" $new/opt/relay
mount -o remount,bind,ro $new/opt/relay
cp "$5/bridge.py" $new/opt/bridge/
mkdir -p "$new$box"
mount --bind "$box" "$new$box"
mount -o remount,bind,ro $new
cd $new
pivot_root . .
umount -l .
cd "$box"
python3 /opt/bridge/bridge.py /opt/relay/relay.sock 8817 </dev/null >/dev/null 2>&1 &
# An ordinary user again, with no way to undo the mounts above.
exec unshare -U --map-user=1000 --map-group=1000 timeout -k 5 "$4" \
  setpriv --no-new-privs bash -c "$(echo "$3" | base64 -d)"
' _ "$B" "$R" "$3" "$4" "$H"
