#!/usr/bin/env bash
# What a GitHub-hosted runner offers for watching a test user from outside.
# Read-only questions about the runner; changes nothing that outlives the job.
# Answers the "runner probe" part of the agreed split (review note 21, section 3):
# audit rules, fanotify, KVM, BTF, per-user network drop, systemd slice device filter.
# Prints one Markdown table on stdout and the same as JSON in $1 (default probe.json).
set -u
OUT="${1:-probe.json}"
rows=()
row() { rows+=("$1|$2|$3"); printf '| %s | %s | %s |\n' "$1" "$2" "$3"; }
have() { command -v "$1" >/dev/null 2>&1; }

echo "| probe | result | detail |"
echo "| --- | --- | --- |"
row "kernel" "info" "$(uname -srm)"
row "os" "info" "$(. /etc/os-release; echo "$PRETTY_NAME")"
row "cpus / memory" "info" "$(nproc) cpus, $(awk '/MemTotal/{printf "%.1f GiB",$2/1048576}' /proc/meminfo)"
row "passwordless sudo" "$(sudo -n true 2>/dev/null && echo yes || echo no)" "the probes below that need root use it"

# KVM
if [ -e /dev/kvm ]; then
  if sudo -n test -r /dev/kvm -a -w /dev/kvm; then row "KVM" "yes" "$(ls -l /dev/kvm)"; else row "KVM" "node only" "$(ls -l /dev/kvm)"; fi
else row "KVM" "no" "/dev/kvm absent"; fi
row "qemu-system-aarch64" "$(have qemu-system-aarch64 && echo installed || echo absent)" "apt package qemu-system-arm if absent"

# BTF / eBPF
if [ -r /sys/kernel/btf/vmlinux ]; then row "BTF" "yes" "/sys/kernel/btf/vmlinux $(stat -c %s /sys/kernel/btf/vmlinux) bytes"; else row "BTF" "no" "no /sys/kernel/btf/vmlinux"; fi
row "bpf syscall (unprivileged)" "$(cat /proc/sys/kernel/unprivileged_bpf_disabled 2>/dev/null || echo ?)" "0 allowed, 1 or 2 disabled"
row "bpftrace" "$(have bpftrace && echo installed || echo absent)" ""

# Audit
id sawprobe >/dev/null 2>&1 || sudo -n useradd -M -s /usr/sbin/nologin sawprobe 2>/dev/null
if have auditctl; then
  st=$(sudo -n auditctl -s 2>&1 | tr '\n' ' ' | cut -c1-120); row "auditd" "installed" "$st"
else
  row "auditd" "absent" "try: sudo apt-get install -y auditd"
  if sudo -n apt-get install -y -qq auditd >/dev/null 2>&1; then
    sudo -n systemctl start auditd >/dev/null 2>&1
    st=$(sudo -n auditctl -s 2>&1 | tr '\n' ' ' | cut -c1-120); row "auditd after install" "$( [ -n "$st" ] && echo ok || echo failed)" "$st"
  else row "auditd after install" "failed" "apt-get install failed"; fi
fi
if have auditctl; then
  tmpf=$(mktemp); if sudo -n auditctl -w "$tmpf" -p rwa -k sawprobe >/dev/null 2>&1; then
    chmod 0644 "$tmpf"; sudo -n -u sawprobe cat "$tmpf" >/dev/null 2>&1; cat "$tmpf" >/dev/null; sleep 3
    n=$(sudo -n ausearch -k sawprobe 2>/dev/null | grep -c "type=SYSCALL" || true)
    [ "${n:-0}" -gt 0 ] || n="0 (log: $(sudo -n tail -c 300 /var/log/audit/audit.log 2>/dev/null | tr '\n' ' ' | cut -c1-120))"
    row "audit watch fires" "$(case "$n" in 0*) echo no;; *) echo yes;; esac)" "$n SYSCALL records for one read"
    sudo -n auditctl -W "$tmpf" -p rwa -k sawprobe >/dev/null 2>&1
  else row "audit watch fires" "no" "auditctl -w refused"; fi; rm -f "$tmpf"
fi

# fanotify (via python ctypes, needs CAP_SYS_ADMIN)
fan=$(sudo -n python3 - <<'P' 2>&1
import ctypes, os
libc = ctypes.CDLL(None, use_errno=True)
fd = libc.fanotify_init(0x00000000, os.O_RDONLY)
print("yes" if fd >= 0 else "no errno %d" % ctypes.get_errno())
P
)
row "fanotify_init (root)" "$fan" "FAN_CLASS_NOTIF"

# Per-user network drop
id sawprobe >/dev/null 2>&1 || sudo -n useradd -M -s /usr/sbin/nologin sawprobe 2>/dev/null
if have nft && sudo -n nft add table inet sawprobe 2>/dev/null; then
  sudo -n nft add chain inet sawprobe out '{ type filter hook output priority 0; }' 2>/dev/null
  sudo -n nft add rule inet sawprobe out meta skuid sawprobe drop 2>/dev/null
  r=$(sudo -n -u sawprobe timeout 5 curl -s -o /dev/null -w '%{http_code}' https://github.com 2>&1 || true)
  me=$(timeout 5 curl -s -o /dev/null -w '%{http_code}' https://github.com 2>&1 || true)
  row "nft per-user drop" "$([ "$r" = "000" ] && [ "$me" != "000" ] && echo works || echo unclear)" "test user got '$r', runner user got '$me'"
  sudo -n nft delete table inet sawprobe 2>/dev/null
else row "nft per-user drop" "no" "nft missing or refused"; fi

# systemd: user slice device filter and lingering
row "systemd" "info" "$(systemctl --version | head -1)"
# DevicePolicy=closed always allows the standard pseudo devices (null, zero,
# full, random, urandom, tty, ptmx), so test with a node outside that list: a
# world-readable copy of /dev/loop-control's device numbers made for the probe.
node=/tmp/sawprobe-node
sudo -n rm -f "$node"; sudo -n mknod -m 0666 "$node" c 10 237 2>/dev/null
open_ok() { sudo -n systemd-run --uid=sawprobe --wait -q "$@" -- python3 -c "import os; os.close(os.open('$node', os.O_RDONLY))" 2>/dev/null; }
if open_ok; then base=yes; else base=no; fi
if open_ok -p DevicePolicy=closed; then filt=opened; else filt=refused; fi
row "DevicePolicy=closed bites" "$([ "$base" = yes ] && [ "$filt" = refused ] && echo yes || echo unclear)" "0666 char node: without filter opened=$base, with DevicePolicy=closed $filt"
sudo -n rm -f "$node"
row "cgroup version" "info" "$(stat -fc %T /sys/fs/cgroup)"
row "landlock" "$(grep -qw landlock /sys/kernel/security/lsm 2>/dev/null && echo yes || echo no)" "$(cat /sys/kernel/security/lsm 2>/dev/null)"
row "hidepid on /proc" "info" "$(findmnt -no OPTIONS /proc)"
row "containers" "info" "$(have docker && docker --version || echo no docker)"

python3 - "$OUT" "${rows[@]}" <<'P'
import json, sys
out = sys.argv[1]
rows = [dict(zip(("probe", "result", "detail"), r.split("|", 2))) for r in sys.argv[2:]]
json.dump({"schema": "saw-runner-probe-1", "rows": rows}, open(out, "w"), indent=1)
P
