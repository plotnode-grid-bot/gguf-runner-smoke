"""Memory guard: pick the number of server slots that fits the machine.

Estimated peak = model file + overhead + slots x (slot_ctx / 2048) x cost per
2,048 tokens per slot. The budget is MemTotal minus a margin. Slots go 4, then
2, then 1, until the estimate fits. With load mode none the weights are read
into anonymous memory, so the file size is a fair first term (gpt-oss-20b:
10.8 GiB file, 11.0 GiB peak at one slot of 2,048).
"""
GIB = 1024 ** 3
DEFAULT_OVERHEAD_GIB = 0.5
DEFAULT_GIB_PER_2K = 0.05
DEFAULT_MARGIN_GIB = 1.2
SLOT_STEPS = (4, 2, 1)


def mem_total_kib(text=None):
    if text is None:
        try:
            with open("/proc/meminfo", encoding="utf-8") as fh:
                text = fh.read()
        except OSError:
            return None
    for line in text.splitlines():
        if line.startswith("MemTotal:"):
            return int(line.split()[1])
    return None


def estimate_gib(file_bytes, slots, slot_ctx, overhead_gib=DEFAULT_OVERHEAD_GIB, gib_per_2k=DEFAULT_GIB_PER_2K):
    return file_bytes / GIB + overhead_gib + slots * (slot_ctx / 2048) * gib_per_2k


def choose_slots(file_bytes, mem_kib, want_slots, slot_ctx, overhead_gib=DEFAULT_OVERHEAD_GIB,
                 gib_per_2k=DEFAULT_GIB_PER_2K, margin_gib=DEFAULT_MARGIN_GIB):
    """Return the decision as a dict. "slots" is what to use.

    When even one slot does not fit, "fits" is false and slots is 1: the run
    goes ahead and the record says so.
    """
    steps = [s for s in SLOT_STEPS if s <= want_slots] or [1]
    decision = {"want_slots": want_slots, "slot_ctx": slot_ctx, "file_gib": round(file_bytes / GIB, 3),
                "overhead_gib": overhead_gib, "gib_per_2k_per_slot": gib_per_2k, "margin_gib": margin_gib,
                "mem_total_gib": round(mem_kib / 1024 ** 2, 3) if mem_kib else None, "tried": []}
    if not mem_kib:
        decision.update(slots=want_slots, fits=None, budget_gib=None, note="MemTotal unknown; no guard")
        return decision
    budget = mem_kib / 1024 ** 2 - margin_gib
    decision["budget_gib"] = round(budget, 3)
    for s in steps:
        est = estimate_gib(file_bytes, s, slot_ctx, overhead_gib, gib_per_2k)
        decision["tried"].append({"slots": s, "estimate_gib": round(est, 3)})
        if est <= budget:
            decision.update(slots=s, fits=True, estimate_gib=round(est, 3),
                            note="fits" if s == want_slots else f"reduced from {want_slots} to {s} slots")
            return decision
    decision.update(slots=1, fits=False, estimate_gib=decision["tried"][-1]["estimate_gib"],
                    note="even one slot is over the budget; running with 1 slot")
    return decision
