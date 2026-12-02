"""Read the few numbers of a GGUF file header that decide the size of the KV cache.

The KV cache is the server's per-token working memory. It is allocated in full when
the server starts: 2 (keys and values) x layers x context tokens x KV width x 2 bytes
(16-bit floats). The KV width is KV heads x head size. Models with grouped attention
have few KV heads and a small cache; older designs have as many KV heads as heads and
a cache several times larger. Measured: a 6.7B model with 32 layers and 32 KV heads of
128 takes 8.0 GiB at 16,384 context tokens, twice its own file size.

Only the header is read. Nothing in the file is executed or trusted beyond being numbers.
"""
import struct

GIB = 1024 ** 3
MAX_KEYS = 4096
MAX_STRING = 1 << 20
MAX_ARRAY = 1 << 22
SCALARS = {0: "<B", 1: "<b", 2: "<H", 3: "<h", 4: "<I", 5: "<i", 6: "<f", 7: "<?", 10: "<Q", 11: "<q", 12: "<d"}


class GgufError(ValueError):
    pass


def _read(fh, n):
    data = fh.read(n)
    if len(data) != n:
        raise GgufError("file ends inside the header")
    return data


def _scalar(fh, kind):
    fmt = SCALARS.get(kind)
    if fmt is None:
        raise GgufError(f"unknown value type {kind}")
    return struct.unpack(fmt, _read(fh, struct.calcsize(fmt)))[0]


def _string(fh, keep=True):
    n = struct.unpack("<Q", _read(fh, 8))[0]
    if n > MAX_STRING:
        raise GgufError("string too long")
    data = _read(fh, n)
    return data.decode("utf-8", "replace") if keep else None


def _value(fh, kind, keep):
    if kind == 8:
        return _string(fh, keep)
    if kind == 9:
        item = struct.unpack("<I", _read(fh, 4))[0]
        count = struct.unpack("<Q", _read(fh, 8))[0]
        if count > MAX_ARRAY:
            raise GgufError("array too long")
        if item == 8:
            out = [_string(fh, keep) for _ in range(count)]
            return out if keep else None
        fmt = SCALARS.get(item)
        if fmt is None:
            raise GgufError(f"unknown array item type {item}")
        size = struct.calcsize(fmt)
        data = _read(fh, size * count)
        if not keep:
            return None
        return [struct.unpack_from(fmt, data, i * size)[0] for i in range(count)]
    return _scalar(fh, kind)


def read_meta(path):
    """Return {key: value} for the general.* and architecture keys of a GGUF file."""
    out = {}
    with open(path, "rb") as fh:
        if _read(fh, 4) != b"GGUF":
            raise GgufError("not a GGUF file")
        version = struct.unpack("<I", _read(fh, 4))[0]
        if version < 2:
            raise GgufError(f"GGUF version {version} is not supported")
        _tensors, n_kv = struct.unpack("<QQ", _read(fh, 16))
        if n_kv > MAX_KEYS:
            raise GgufError("too many metadata keys")
        for _ in range(n_kv):
            key = _string(fh)
            kind = struct.unpack("<I", _read(fh, 4))[0]
            keep = not key.startswith("tokenizer.")
            val = _value(fh, kind, keep)
            if keep:
                out[key] = val
    return out


def kv_shape(meta):
    """Return {"layers", "kv_width_sum", "arch"} or None when the header lacks the numbers.

    kv_width_sum is the sum over layers of KV heads x head size.
    """
    arch = meta.get("general.architecture")
    if not isinstance(arch, str):
        return None
    get = lambda name: meta.get(f"{arch}.{name}")  # noqa: E731
    layers, emb, heads = get("block_count"), get("embedding_length"), get("attention.head_count")
    kv_heads = get("attention.head_count_kv")
    if kv_heads is None:
        kv_heads = heads
    if isinstance(heads, list):
        heads_first = next((h for h in heads if h), None)
    else:
        heads_first = heads
    if not all(isinstance(x, int) and x > 0 for x in (layers, emb)) or not heads_first:
        return None
    head = get("attention.key_length")
    if not isinstance(head, int) or head <= 0:
        head = emb // heads_first
    if isinstance(kv_heads, list):
        per_layer = [int(k) for k in kv_heads[:layers]] + [int(heads_first)] * max(0, layers - len(kv_heads))
    else:
        per_layer = [int(kv_heads)] * layers
    if any(k < 0 for k in per_layer):
        return None
    return {"arch": arch, "layers": layers, "kv_width_sum": sum(k * head for k in per_layer)}


def kv_gib(shape, ctx_tokens, bytes_per_value=2):
    """KV cache size in GiB for a total context of ctx_tokens."""
    return 2 * shape["kv_width_sum"] * ctx_tokens * bytes_per_value / GIB


def kv_shape_of_file(path):
    """kv_shape for a file, or None when it cannot be read. Never raises."""
    try:
        return kv_shape(read_meta(path))
    except (OSError, GgufError, struct.error, ValueError, TypeError):
        return None
