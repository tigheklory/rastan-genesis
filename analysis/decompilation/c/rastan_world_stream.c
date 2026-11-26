/* Original arcade PC080SN Layer B descriptor stream, corrected in PROMT-ID-0197.
 * Byte-faithful control flow is in raw/00055c4a.c. This is a semantic summary.
 *
 * The $0507C5 byte indexed by the seed cursor chooses a pair. $0503A0
 * multiplies it by 12 and adds $03951C. Both six-byte halves belong to
 * Layer B. Each half contains a full attr word and a 32-bit strip address.
 *
 * $0503DC fills the 64-column ring. The live stream then continues from
 * the following descriptor. $055C7A publishes one column with 64 pairs
 * of attr and tile. A source address is strip + row*32 + subcolumn*2.
 * The chip tail is the $C00000 name-RAM walk with a 256-byte row stride.
 *
 * $055B3C selects whether to publish. $055BEC advances the six-byte
 * descriptor after 16 columns. $055C22 resets the 64-column ring
 * position and arms the round-indexed palette update. The backward
 * update $055BB6 changes scroll and fractional carry alone.
 *
 * Layer A has its own $055948/$0559B2 descriptor path. Its visual
 * column writer and collision output are distinct from this B stream.
 * A native semantic cut uses descriptor/column intent before the
 * chip-specific address calculation and per-row writes.
 */
