Write rate_limiter.

It replays a token bucket over a list of request times (ticks) and returns Option of a vector with one bool per request: true if the request is allowed, false if it is refused.

Validation comes first. Return None when capacity is 0, when refill_every is 0, or when times is not sorted. Sorted means non-decreasing: two equal neighbours are fine, but any time that is smaller than the one before it makes the whole input invalid (even if it is the last one). An empty times list with valid capacity and refill_every returns Some of an empty vector.

The bucket holds at most capacity tokens. It starts full. Its refill timer is a tick number. Handle the requests in order. For a request at tick t:
1. Refill. If the bucket is full, set the timer to t (a full bucket does not save up time). Otherwise let gained be (t - timer) divided by refill_every, rounded down. If tokens plus gained reaches capacity or more, the bucket becomes full and the timer is set to t. If not, tokens grows by gained and the timer moves forward by gained times refill_every, so the leftover ticks are kept for later.
2. Decide. If the bucket now holds at least one token, remove one token and the request is allowed. Otherwise it is refused and nothing changes.

Times can be anywhere in the u32 range, up to u32::MAX, and so can capacity and refill_every. Do not overflow or panic.

Example: capacity 2, refill_every 3 and times 0, 0, 0, 2, 3, 3 returns true, true, false, false, true, false. At tick 3 one token has come back (3 ticks since tick 0), and it is used by the first request at 3.

Example: times 5, 4 returns None.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
