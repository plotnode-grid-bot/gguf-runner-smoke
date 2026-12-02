Write book_slots.

It decides which booking requests to accept. Every interval is a pair (start, end) of u32 and is half-open: it covers the integers x with start <= x < end. So the end itself is not covered, and (2, 5) and (5, 9) only touch.

An interval with start >= end is invalid. It covers nothing. Do not swap its ends.

booked is a list of existing bookings. Ignore any invalid interval in it. Bookings in booked may overlap each other, appear in any order, and repeat.

requests is a list of requests. Go through it in order, from index 0:
- An invalid request is rejected.
- A valid request is rejected if it overlaps any valid interval in booked, or overlaps any request that was already accepted. Two valid intervals overlap when they share at least one integer. Touching is not overlap.
- Otherwise the request is accepted, and from then on it counts as booked.
- A rejected request never blocks a later request.

Return the indexes of the accepted requests, in increasing order. Values can be anywhere in the u32 range, up to u32::MAX.

Example: booked (0, 4) and requests (4, 6), (5, 8), (6, 8), (3, 5) returns 0 and 2. Request 1 overlaps the accepted request 0 at the integer 5. Request 3 overlaps the booking at the integer 3.

Example: no bookings and requests (3, 3), (7, 2) returns an empty list.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
