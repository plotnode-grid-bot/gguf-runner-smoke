Write elevator_plan.

It plans the order in which an elevator visits the requested floors. The building has floors numbered 0 up to floors minus 1. The elevator starts on floor start and is first heading up if up is true, or down if up is false. It returns Option of the list of floors in the order they are visited.

If start is not a valid floor (start >= floors), return None. This includes floors equal to 0.

requests is a list of floors, in any order, and it may repeat a floor. A requested floor that is not a valid floor (>= floors) is ignored. A floor that is requested several times is visited once.

The elevator sweeps. It keeps going in its first direction and visits every requested floor on the way, in the order it meets them. The floor it starts on counts as being on the way, so if start itself is requested it is visited first, before anything else, whichever direction the elevator is heading. When no requested floor is left ahead, the elevator turns around once and visits all the remaining requested floors, which lie behind the start floor, in the order it meets them going back. It does not visit a floor twice, and it does not go beyond the last requested floor in either direction.

So heading up, the plan is: the requested floors from start upward in increasing order, then the requested floors below start in decreasing order. Heading down, the plan is: the requested floors from start downward in decreasing order, then the requested floors above start in increasing order.

No requested floors, or only ignored ones, gives Some of an empty vector.

Example: floors 10, start 5, up, requests 7, 2, 5, 9, 2, 12 returns Some of 5, 7, 9, 2. The floor 12 is ignored and the second 2 is dropped.

Example: the same input but heading down returns Some of 5, 2, 7, 9.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
