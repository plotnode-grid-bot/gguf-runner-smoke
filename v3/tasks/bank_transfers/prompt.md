Write bank_transfers.

It applies money transfers between accounts, one after another, and returns a pair: the final balances, and the indexes of the transfers that were skipped.

balances holds the starting balance of each account. The account numbers are the indexes into balances, counted from 0. Each transfer is a triple (from, to, amount): move amount from account from to account to.

Go through transfers in order, from index 0. A transfer is skipped, which means nothing changes at all for it, when any of these holds:
- from or to is not a valid account number (it is >= balances.len());
- from and to are the same account;
- the amount is more than the current balance of the from account;
- adding the amount to the current balance of the to account would be more than u64::MAX (a total of exactly u64::MAX is fine).

Otherwise the transfer is applied: from loses amount and to gains amount. A transfer with amount 0 between two different valid accounts is applied, not skipped.

A skipped transfer does not stop the later transfers. Each transfer is judged against the balances as they are after the earlier transfers, not against the starting balances.

Return (balances after all transfers, indexes of skipped transfers in increasing order). With no transfers, the balances are returned unchanged and the list of skipped indexes is empty.

Example: balances 10 and 5, transfers (0, 1, 4), (0, 1, 7), (1, 0, 9), (0, 2, 1) returns the pair below. After the first transfer the balances are 6 and 9, the second is skipped (7 is more than 6), the third gives 15 and 0, the fourth is skipped (account 2 does not exist). The result is ([15, 0], [1, 3]).

Example: balances 5, 5 and one transfer (1, 1, 0) returns ([5, 5], [0]).

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
