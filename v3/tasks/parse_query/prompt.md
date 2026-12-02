Write parse_query.

It takes the query part of a URL (without a leading question mark) and returns Option<Vec<(String, String)>>: the key and value pairs in the order they appear. It returns None when any rule below is broken.

- The empty string gives Some of an empty vector.
- Any other string is split on every '&' into segments. Every segment is a pair. Splitting happens on the raw text, before any decoding.
- A segment is split at its FIRST '=' into a key (before it) and a value (after it). A later '=' belongs to the value. A segment with no '=' has an empty value.
- A key that is empty in the raw text makes the whole result None. That covers "=x", an empty segment such as the middle of "a=1&&b=2", and a trailing or leading '&'. An empty value is fine.
- Key and value are decoded separately: '+' becomes a space, and "%XY" becomes one byte, where X and Y are exactly two hex digits (0-9, a-f, A-F, either case). A '%' that is not followed by two hex digits is an error: the whole result is None ("%4" at the end, "%zz", "%+5", "%-1" are all errors). Every other character is copied as it is.
- A '+' that comes from "%2B" stays a plus sign. Only a raw '+' becomes a space. Decoding never creates a new '&' or '=' split.
- After decoding, the bytes of a key or a value must form valid UTF-8, otherwise the result is None. Multi-byte characters can arrive either raw or as several %XY escapes.
- Duplicate keys are kept: every pair stays, in order.

Example: "a=1&b=two&a=3" gives Some([("a", "1"), ("b", "two"), ("a", "3")]).

Example: "q=a+b%21&flag" gives Some([("q", "a b!"), ("flag", "")]). "x=%4" gives None.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
