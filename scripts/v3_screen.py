"""Offline near-pair counts for unsigned 64-bit difference hashes."""
from collections import defaultdict
from itertools import combinations
from random import Random
from statistics import median
from timeit import repeat


def near_pairs(hashes):
    """Count unordered pairs at Hamming distance <=2, including duplicates."""
    index = defaultdict(dict)
    total = 0
    for h in hashes:
        if type(h) is not int or not 0 <= h < 2**64:
            raise ValueError("expected unsigned 64-bit integer")
        # Two errors leave at least one of three disjoint bands unchanged.
        seen = set()
        for offset, mask in ((0, 2097151), (21, 2097151), (42, 4194303)):
            bucket = index[offset, (h >> offset) & mask]
            for other, count in bucket.items():
                if other not in seen and (h ^ other).bit_count() <= 2:
                    total += count
                    seen.add(other)
            bucket[h] = bucket.get(h, 0) + 1
    return total


if __name__ == "__main__":
    rng = Random(260)
    rows = [rng.getrandbits(64) for _ in range(2000)]
    rows += [x ^ 3 for x in rows] + rows[:100] + [0, 0, 1, 7, 2**64 - 1]

    def exhaustive():
        return sum((x ^ y).bit_count() <= 2 for x, y in combinations(rows, 2))

    if near_pairs(rows) != exhaustive():
        raise RuntimeError("pair count mismatch")
    print(len(rows), near_pairs(rows))
    for method in (exhaustive, lambda: near_pairs(rows)):
        print(median(repeat(method, number=1, repeat=3)))

