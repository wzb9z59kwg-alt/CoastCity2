# Crown City: SV — 120 Hz performance candidate

Based on the isolated 7,314-building New City mainland test. No geometry, texture, shader, LOD cutoff, collision or render-quality preset is changed by this patch.

- During active New City play, the two asynchronous detail-tile workers share one cooperative 2 ms CPU build turn per display animation frame. A single generator step or GPU upload may exceed this soft budget; menu/startup still uses the original 8 ms timer slices. Slower background builds may delay new tiles when travelling.
- Visible detail selection and stable tile/lot order retain the original scores/cutoffs; only rejected far-lot scoring/sorting and repeated comparator calculations are removed.
- The immutable map has a single cold world construction even with concurrent requests. Successful read-only metadata/tile responses reuse exact UTF-8 JSON and existing level-1 gzip bytes in a bounded 25-entry process cache. No change to HTTP authorization or browser cache policy; the first uncached request still performs its original work.
- Open the actual game on a 120 Hz device and call `window.wcFrameDiagnostics()` in the browser developer console to inspect render-submission FPS, sample count, p50/p95/max frame interval and the 8.33 ms target. The frame loop follows the display's requestAnimationFrame cadence. These are submitted-frame timings, not guaranteed GPU presentation or a 120 FPS cap.

Local validation with the actual mainland source data: 3,960 camera/tile cases of unchanged building selection/order; shared builder turn, cancellation/cleanup, original startup slice, and diagnostic clock regression; exact JSON/gzip bytes; concurrent world singleton; 7,314 lots. JS syntax and Python compilation passed. One warm-metadata encoding microbenchmark measured approximately 29.6 ms for uncached encoding/compression versus a sub-0.01 ms in-process cache lookup; this excludes HTTP transfer and first-time world construction. No GPU or end-to-end live gameplay benchmark was performed; 120 FPS is not certified. No deployment or merge is part of this test.

Run: `node test_wc_120fps.cjs` and `python -m unittest -v test_wc_newcity_loading_cache`.
