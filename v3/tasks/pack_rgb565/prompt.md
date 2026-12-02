Write pack_rgb565.

RGB565 stores a colour in 16 bits: 5 bits of red (the top bits), then 6 bits of green, then 5 bits of blue (the lowest bits). This function packs a colour, and also tells you which colour a screen shows when it reads the packed value back. It takes red, green and blue as three u32 values and returns Option<(u32, u32, u32, u32)>: (packed, shown_red, shown_green, shown_blue).

1. Each of red, green and blue must be from 0 to 255. If any of them is above 255, the result is None.
2. Packing. Shorten each 8-bit value by dropping its low bits (no rounding), using integer division: r5 = red / 8, g6 = green / 4, b5 = blue / 8. The packed value is r5 * 2048 + g6 * 32 + b5. It is always from 0 to 65535.
3. Reading back. Each shortened part is expanded back to the range 0 to 255, rounded to the nearest whole number, with this exact integer formula (again integer division):
   - shown_red = (r5 * 255 + 15) / 31
   - shown_green = (g6 * 255 + 31) / 63
   - shown_blue = (b5 * 255 + 15) / 31

   Use r5, g6 and b5 from step 2, not the original values.

The result is Some((packed, shown_red, shown_green, shown_blue)). The shown colour is often a little different from the input colour, because packing loses the low bits.

Example: red 255, green 128, blue 0 gives Some((64512, 255, 130, 0)). Here r5 is 31, g6 is 32 and b5 is 0.

Example: red 8, green 4, blue 8 gives Some((2081, 8, 4, 8)), since r5, g6 and b5 are all 1. Red 256, green 0, blue 0 gives None.

Use the standard library only. No main, no tests, no crates. A private helper is allowed.
