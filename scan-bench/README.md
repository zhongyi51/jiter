# Native AArch64 string scan experiment

Run from the repository root on a little-endian Linux AArch64 host with Rust stable, Python 3, patch and GNU binutils.

    bash scan-bench/run.sh

This compares four builds of Jiter at d430e29. The x86-64 changes from PR 348 do not run on ARM. The mask experiment uses the existing NEON mask with four bits per lane.

| Build | Position of the first special byte | Range decoder |
| --- | --- | --- |
| base | Scalar table search | Original |
| mask | NEON mask and trailing zeros | Original |
| hybrid | NEON mask and trailing zeros | Handle an immediate quote or backslash directly |
| scalar_fast | Scalar table search | Handle an immediate quote or backslash directly |

The range decoder ignores ASCII tracking, so the fast-path builds start this flag at false. String decoding still tracks ASCII. These patches are experimental. They do not modify the repository sources outside the benchmark scratch directory.

For each API the program checks the traversal checksum, warms up twice, and measures 24 rounds on one logical CPU. Each sample parses at least four million bytes from memory. The report gives the change in executable .text bytes and median paired throughput changes in percent relative to base. Higher throughput is better. Fixtures include the same 16,384 strings grouped and shuffled, adjacent escapes, separated escapes, and variable distances between escapes. The raw timing files stay in results.
