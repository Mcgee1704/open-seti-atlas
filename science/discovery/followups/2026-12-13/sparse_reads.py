"""Read either end of a verified fixed-size bitshuffle/LZ4 telescope chunk."""

import http.client, struct
import numpy as np
from archive_windows import (
    read_prefix,
    decode_window,
    GROUP_FLOATS,
    GROUP_BYTES,
    LZ4_BOUND,
)


def suffix_windows(packet, total_groups, locations, scratch):
    """Walk unambiguous length-prefixed groups backwards from the known chunk end."""
    earliest = min(lo // GROUP_FLOATS for lo, hi in locations)
    end = len(packet)
    needed = {
        g
        for lo, hi in locations
        for g in range(lo // GROUP_FLOATS, (hi - 1) // GROUP_FLOATS + 1)
    }
    decoded = {}
    for group in range(total_groups - 1, earliest - 1, -1):
        left = max(0, end - 4 - LZ4_BOUND)
        right = end - 4
        if right <= left:
            raise ValueError("Missing compressed suffix")
        # Strided big-endian lengths at every possible byte offset. Exactly one
        # length must reach the previously established boundary.
        count = right - left
        lengths = np.ndarray(
            (count,), dtype=">u4", buffer=packet, offset=left, strides=(1,)
        )
        pos = np.flatnonzero(
            lengths == np.arange(end - left - 4, end - right - 4, -1, dtype="u4")
        )
        if len(pos) != 1:
            raise ValueError("Ambiguous compressed suffix boundary")
        start = left + int(pos[0])
        if group in needed:
            scratch.id.write_direct_chunk(
                (0,), struct.pack(">QI", GROUP_BYTES, GROUP_BYTES) + packet[start:end]
            )
            scratch.flush()
            scratch.refresh()
            decoded[group] = scratch[:]
        end = start
    output = []
    for lo, hi in locations:
        first = lo // GROUP_FLOATS
        together = np.concatenate(
            [decoded[g] for g in range(first, (hi - 1) // GROUP_FLOATS + 1)]
        )
        output.append(together[lo - first * GROUP_FLOATS : hi - first * GROUP_FLOATS])
    return output


def get_windows(conn, path, header, offset, size, width, locations, scratch):
    if width % GROUP_FLOATS or not all(0 <= lo < hi <= width for lo, hi in locations):
        raise ValueError("Unexpected group boundaries")
    n = width // GROUP_FLOATS
    first = min(lo // GROUP_FLOATS for lo, hi in locations)
    last = max((hi - 1) // GROUP_FLOATS for lo, hi in locations)

    def get(start, length):
        for attempt in range(4):
            try:
                return read_prefix(conn, path, header, start, length)
            except (OSError, http.client.HTTPException):
                conn.close()
                if attempt == 3:
                    raise

    suffix = min(size, (n - first) * (4 + LZ4_BOUND))
    prefix = min(size, 12 + (last + 1) * (4 + LZ4_BOUND))
    if suffix < prefix:
        packet = get(offset + size - suffix, suffix)
        try:
            return suffix_windows(packet, n, locations, scratch), "suffix"
        except ValueError:
            pass
    packet = get(offset, prefix)
    return [
        decode_window(packet, width, lo, hi, scratch) for lo, hi in locations
    ], "prefix"
