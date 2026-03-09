---
status: complete
phase: 02-gadget-decomposition-and-ring-geometry
source: 02-01-SUMMARY.md, 02-02-SUMMARY.md
started: 2026-03-09T22:30:00Z
updated: 2026-03-09T22:45:00Z
---

## Current Test

[testing complete]

## Tests

### 1. Gadget Vector Construction
expected: Running `gadget_vector(q=17, base=2, depth=3)` produces [9, 4, 2].
result: pass

### 2. Gadget Decomposition Digit Range
expected: gadget_decompose on a polynomial with q=17, base=2, depth=3 produces digits all in signed balanced range (-B/2, B/2] = {0, 1}. Each coefficient decomposes into exactly 3 digits.
result: pass

### 3. Gadget Roundtrip Approximation
expected: reconstruct(gadget_decompose(poly)) produces coefficients close to original with per-coefficient error bounded by q/B^l + 1. For q=17, B=2, l=3: max error <= 3.
result: pass

### 4. Ring Embedding (embed_at)
expected: embed_at(small_elem, slot=0, d, n_out) places coefficients at stride-d positions in larger ring. [a,b] with d=2 becomes [a, 0, b, 0].
result: pass

### 5. Ring Projection (project_at)
expected: project_at(big_elem, slot=0, d) extracts coefficients at stride-d positions. Inverse of embed_at for same slot.
result: pass

### 6. Embed/Project Roundtrip (Exact)
expected: project(embed(elements)) recovers original elements exactly — lossless roundtrip.
result: pass

### 7. Public API Exports
expected: All 7 Phase 2 names importable from pir.primitives: gadget_vector, gadget_decompose, reconstruct, embed_at, project_at, embed, project.
result: pass

## Summary

total: 7
passed: 7
issues: 0
pending: 0
skipped: 0

## Gaps

[none yet]
