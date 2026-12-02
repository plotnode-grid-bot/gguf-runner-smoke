Write join_path.

It joins a base path and a relative path as plain text, and returns Option<String>. It never touches the file system. You can rely on base being normal: it is either "/" or it starts with '/' and holds one or more non-empty names separated by single '/' characters, with no trailing '/' and no "." or ".." name (for example "/srv" or "/srv/app/data").

The relative path rel is cut at every '/' into segments. Process the segments from left to right, keeping a list of names that start out empty (the base itself is never part of this list):

- A segment "." changes nothing.
- A segment ".." removes the last name in the list. If the list is empty, the path would leave the base, and the answer is None. (The base's own names can never be removed, so "/srv" with ".." is None.)
- Any other non-empty segment is a name and is added to the list. That includes "...", "..a", "a.", a segment with spaces, and a segment with a backslash.
- An empty segment is invalid, so the answer is None. This covers a leading '/', a double "//", and any other empty piece, with ONE exception: a single '/' at the very end of rel is allowed and ignored, as long as something comes before it ("a/b/" is fine, but "a/b//" and "/" are not).
- An empty rel (zero characters) has no segments and gives the base unchanged.

The first problem found, going left to right, gives None, even when later segments would have fixed it ("../a" is None).

On success the result is the base followed by '/' and each name in the list joined with '/'. When the list is empty the result is the base unchanged. When the base is "/" do not produce a double slash: base "/" and names a, b give "/a/b". The result never ends with '/' unless it is just "/".

Example: base "/srv/app" and rel "x/./y/../z" gives Some("/srv/app/x/z").

Example: base "/srv" and rel "a/../.." gives None. Base "/" and rel "a/.." gives Some("/").

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
