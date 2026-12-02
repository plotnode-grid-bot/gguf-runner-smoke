"""A heartbeat for long generation jobs: one line of memory facts every N seconds.

Why: when a hosted runner runs out of memory the whole machine is taken away and
nothing is uploaded. The job log is streamed while the job runs, so these lines
are what survives. They show whether memory was climbing before a death.

Each line: seconds since start, requests finished, MemAvailable, SwapFree of
SwapTotal, the server's resident memory (VmRSS), its peak (VmHWM), its swapped
memory (VmSwap), the 1-minute load, and free disk. The summary (lowest
MemAvailable, highest RSS and swap) goes into generation.json.
"""
import os
import shutil
import threading
import time

KIB_PER_GIB = 1024 * 1024
LOW_AVAILABLE_GIB = 0.75


def read_kib(path, names):
    """Fields of a /proc file whose lines look like 'Name:   123 kB'."""
    out = {}
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                key, _, rest = line.partition(":")
                if key in names:
                    parts = rest.split()
                    if parts and parts[0].isdigit():
                        out[key] = int(parts[0])
    except OSError:
        pass
    return out


def gib(kib):
    return None if kib is None else round(kib / KIB_PER_GIB, 2)


def sample(pid=None, disk_path=".", meminfo="/proc/meminfo", proc_root="/proc"):
    mem = read_kib(meminfo, {"MemTotal", "MemAvailable", "SwapTotal", "SwapFree"})
    row = {"avail_gib": gib(mem.get("MemAvailable")), "mem_total_gib": gib(mem.get("MemTotal")),
           "swap_total_gib": gib(mem.get("SwapTotal")), "swap_free_gib": gib(mem.get("SwapFree")),
           "rss_gib": None, "hwm_gib": None, "vmswap_gib": None}
    if pid:
        st = read_kib(f"{proc_root}/{pid}/status", {"VmRSS", "VmHWM", "VmSwap"})
        row.update(rss_gib=gib(st.get("VmRSS")), hwm_gib=gib(st.get("VmHWM")), vmswap_gib=gib(st.get("VmSwap")))
    try:
        row["load1"] = round(os.getloadavg()[0], 1)
    except OSError:
        row["load1"] = None
    try:
        row["disk_free_gib"] = round(shutil.disk_usage(disk_path).free / 1024 ** 3, 1)
    except OSError:
        row["disk_free_gib"] = None
    return row


def fmt(v):
    return "-" if v is None else str(v)


class Heartbeat:
    """Prints a line every `every_s` seconds until stopped. Thread-safe to stop twice."""

    def __init__(self, pid_of, done_of, total, every_s=30.0, disk_path=".", out=print):
        self.pid_of, self.done_of, self.total = pid_of, done_of, total
        self.every_s, self.disk_path, self.out = every_s, disk_path, out
        self.t0 = time.monotonic()
        self.rows = 0
        self.min_avail = None
        self.max_rss = None
        self.max_vmswap = None
        self.max_swap_used = None
        self.first = None
        self.last = None
        self._stop = threading.Event()
        self._thread = None

    def beat(self):
        try:
            pid = self.pid_of()
        except Exception:  # noqa: BLE001 - a heartbeat must never break the run
            pid = None
        row = sample(pid, self.disk_path)
        row["t_s"] = round(time.monotonic() - self.t0)
        try:
            row["done"] = self.done_of()
        except Exception:  # noqa: BLE001
            row["done"] = None
        self.rows += 1
        self.first = self.first or row
        self.last = row
        if row["avail_gib"] is not None:
            self.min_avail = row["avail_gib"] if self.min_avail is None else min(self.min_avail, row["avail_gib"])
        if row["rss_gib"] is not None:
            self.max_rss = row["rss_gib"] if self.max_rss is None else max(self.max_rss, row["rss_gib"])
        if row["vmswap_gib"] is not None:
            self.max_vmswap = row["vmswap_gib"] if self.max_vmswap is None else max(self.max_vmswap, row["vmswap_gib"])
        if row["swap_total_gib"] is not None and row["swap_free_gib"] is not None:
            used = round(row["swap_total_gib"] - row["swap_free_gib"], 2)
            self.max_swap_used = used if self.max_swap_used is None else max(self.max_swap_used, used)
        low = " LOW-MEMORY" if (row["avail_gib"] is not None and row["avail_gib"] < LOW_AVAILABLE_GIB) else ""
        self.out(f"hb t={row['t_s']}s done={fmt(row['done'])}/{self.total} avail={fmt(row['avail_gib'])}G "
                 f"swapfree={fmt(row['swap_free_gib'])}/{fmt(row['swap_total_gib'])}G "
                 f"rss={fmt(row['rss_gib'])}G hwm={fmt(row['hwm_gib'])}G vmswap={fmt(row['vmswap_gib'])}G "
                 f"load={fmt(row['load1'])} disk={fmt(row['disk_free_gib'])}G{low}", flush=True)
        return row

    def _loop(self):
        while not self._stop.wait(self.every_s):
            self.beat()

    def start(self):
        self.beat()
        self._thread = threading.Thread(target=self._loop, name="heartbeat", daemon=True)
        self._thread.start()
        return self

    def stop(self):
        if self._thread is None:
            return
        self._stop.set()
        self._thread.join(timeout=5)
        self._thread = None
        self.beat()

    def summary(self):
        return {"every_s": self.every_s, "beats": self.rows, "min_avail_gib": self.min_avail,
                "max_server_rss_gib": self.max_rss, "max_server_vmswap_gib": self.max_vmswap,
                "max_swap_used_gib": self.max_swap_used, "first": self.first, "last": self.last}
