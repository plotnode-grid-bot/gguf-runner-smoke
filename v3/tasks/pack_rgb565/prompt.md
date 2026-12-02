Write rgb565.

RGB565 is a way to store a colour in 16 bits: 5 bits of red (the top bits), then 6 bits of green, then 5 bits of blue (the lowest bits). The function has two modes chosen by the bool unpack. It takes the bool and three u32 values x, y and z, and returns Option<(u32, u32, u32)>.

Pack mode (unpack is false): x, y and z are the red, green and blue values, each from 0 to 255. If any of them is above 255 the result is None. Otherwise the 8-bit values are shortened by dropping their low bits (no rounding): r5 = red / 8, g6 = green / 4, b5 = blue / 8 (integer division). The packed value is r5 * 2048 + g6 * 32 + b5, and the result is Some((packed, 0, 0)).

Unpack mode (unpack is true): x is a packed value, and y and z are ignored, whatever they hold. If x is above 65535 the result is None. Otherwise split it: r5 = x / 2048, g6 = (x / 32) mod 64, b5 = x mod 32. Then each part is expanded back to 8 bits to the nearest whole number of the scaled value, with this exact integer formula (the division is integer division):
- red = (r5 * 255 + 15) / 31
- green = (g6 * 255 + 31) / 63
- blue = (b5 * 255 + 15) / 31
The result is Some((red, green, blue)).

Example: pack mode with 255, 128 and 0 gives Some((64512, 0, 0)), since r5 is 31, g6 is 32 and b5 is 0.

Example: unpack mode with x 64512 gives Some((255, 130, 0)). Unpack mode with x 2081 (r5 1, g6 1, b5 1) gives Some((8, 4, 8)).

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
