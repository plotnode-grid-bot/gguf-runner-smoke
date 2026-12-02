Write vending_change.

A machine pays out change in four coin kinds worth 1, 5, 12 and 25. The stock is a tuple of four counts in that same order: (ones, fives, twelves, twenty-fives). Each count can be any u32, including 0 and u32::MAX, and a coin kind can never be used more often than its count.

Return Some of a tuple of four counts, in the same order, that says how many coins of each kind to pay out so that their values add up to exactly amount. Return None when no way exists. An amount of 0 returns Some((0, 0, 0, 0)). The amount is at most 400.

Among all ways, choose by these rules, in this order:
1. Use the fewest coins in total.
2. If several ways use the same number of coins, use the most 25 coins.
3. If still tied, use the most 12 coins.
4. If still tied, use the most 5 coins.

(After rule 4 only one way is left.) Taking the biggest coin first is not always right. For example 15 is best paid as 5 + 5 + 5, not as 12 + 1 + 1 + 1.

Example: amount 15 with stock (10, 10, 10, 10) returns Some((0, 3, 0, 0)).

Example: amount 24 with stock (0, 0, 1, 5) returns None. Two 12 coins are needed and only one exists, and 25 is too big.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
