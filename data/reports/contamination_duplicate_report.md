# Contamination duplicate and grouping report

- Exact duplicate groups: 268
- Byte-identical copies excluded: 268
- Exact duplicate groups crossing the original split: 0
- Exact groups with conflicting annotations: 0
- Foreground-crop/rotation-aware DCT near-duplicate pairs detected and grouped: 58 (9 crossed the original split)
- Connected source groups: 711
- Near-duplicate method: 64-bit DCT pHash after foreground crop, four 90-degree orientations, Hamming distance <= 4.
- The bundled export README describes rotated versions; the stable source-name prefix groups 726 source IDs. All 58 visual hash matches are kept together, including ambiguous similar-bag pairs.
- Physical bag/session/event identity is NOT MEASURED because source IDs are unavailable. Raw source files are unchanged.
- Empty-label images are UNKNOWN, not confirmed negatives.
- The 268 exact-copy groups have no annotation conflicts.

See `contamination_duplicate_report.json` for source-pair details.
