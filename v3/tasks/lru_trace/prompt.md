Write lru_trace.

It simulates a cache that holds keys only (no values) and returns a pair: the final keys, and the number of evictions.

The cache holds at most capacity keys. Process the accesses in order:
- If the key is already in the cache, it is a hit. Nothing is added or evicted, but the key becomes the most recently used one.
- If the key is not in the cache, it is a miss. If the cache is already full (it holds capacity keys), first evict the least recently used key and count one eviction. Then add the new key as the most recently used one.

A hit and an add both count as a use. The least recently used key is the one whose last use is the oldest.

Capacity 0 is special: the cache can never hold a key, so it stays empty, no key is ever evicted, and the eviction count is 0.

Return the keys in the cache from the most recently used to the least recently used, then the eviction count.

Example: capacity 2 and accesses 1, 2, 1, 3 returns ([3, 1], 1). Access 3 evicts 2, because the hit on 1 made 1 more recent than 2.

Example: capacity 3 and no accesses returns ([], 0).

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
