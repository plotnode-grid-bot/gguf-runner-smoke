Write parse_cidr.

It takes a string in the form "a.b.c.d/len" and returns Option<(u32, u8)>: the network address as a u32 and the prefix length. It returns None when the string breaks any rule below.

- There is exactly one '/'. The text before it is the address, the text after it is the prefix length.
- The address has exactly four parts separated by single dots. Each part is 1 to 3 ASCII digits, has no leading zero (so 0 is fine and 00 or 07 is not), and has a value from 0 to 255.
- The prefix length is 1 or 2 ASCII digits, has no leading zero (the same rule as above), and has a value from 0 to 32.
- No other character is allowed anywhere: no sign, no space, no tab, no newline, no letters, no extra dots or slashes.
- The host bits must all be zero. The host bits are the lowest 32 - len bits of the address, where the address is the four parts read as one u32 with the first part in the highest byte. If any host bit is 1 the result is None. A prefix length of 0 therefore only accepts 0.0.0.0, and a prefix length of 32 accepts every address.

On success return the address as that u32 and the prefix length. Nothing is masked or changed: a string that follows every rule gives back exactly its own address.

Example: "192.168.4.0/22" gives Some((3232236544, 22)).

Example: "10.0.0.1/24" gives None, because the lowest 8 bits are not all zero.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
