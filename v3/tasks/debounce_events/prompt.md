Write debounce_events.

It collapses bursts of events that share a key, and returns the indexes of the events that are kept, in increasing order.

Each event is a pair (time, key), both u32. The events are given in arrival order and their times never decrease (equal times are possible). You do not need to check this.

Go through the events from index 0. Key 0 means "no key": an event with key 0 is always kept, and it has no effect on any other event.

For any other key, remember the time of the last event with that key that was kept. An event is dropped when an earlier event with the same key was kept and the gap, time minus the time of that last kept event, is at most window. A gap of exactly window drops the event. A gap of window plus 1 keeps it. Otherwise the event is kept, and its time becomes the new remembered time for its key.

The comparison is always against the last kept event of the key, never against a dropped one. A dropped event does not extend the quiet period. Keys do not affect each other. The first event of a key is always kept. With window 0, only events at exactly the same time as the last kept event of their key are dropped.

Times and window can be anywhere in the u32 range, up to u32::MAX. Do not overflow.

Example: events (0, 1), (5, 1), (10, 1), (12, 2), (30, 1) with window 5 returns 0, 2, 3, 4. Event 1 is dropped because its gap to kept event 0 is 5. Event 2 has gap 10 to event 0, so it is kept.

Example: events (7, 0), (7, 0), (7, 3), (7, 3) with window 100 returns 0, 1, 2.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
