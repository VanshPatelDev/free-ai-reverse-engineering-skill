# Reconstruction checklist

## Make the specification falsifiable

- For each flow write the starting data, user input, visible response, retained state and recovery. Include one observation that would disprove the current model. Change only one variable at a time. Check the same output through two independent paths where possible.
- Freeze acceptance tests before implementation. Preserve expected failures. Separate bugs present in the reference from mismatches introduced in the build. For intentional changes, run the original contract and record each approved divergence.
- Select held-out values before final review. Include an intermediate width, another content length and an unfamiliar action order. Never infer scale from a single crop. Record the source pixel ratio, zoom and scroll position.

## Test by product type

| Product | Edge to exercise | Evidence to keep |
| --- | --- | --- |
| Calculator or checkout fixture | Fractional cents, locale separators, max + one, repeated submission | Conserved totals, rounded units, invalid-state recovery |
| Editor | Undo after drag, cancel midway, snap and keyboard move, resize | Object coordinates, undo count, saved export reopens |
| Search | No results, stale async responses, clear and Back | URL and selected result, focus return, empty state |
| Dashboard | No data, a single point, long labels and narrow screen | Units, aggregation totals, overflow and tooltip placement |
| Booking sandbox | Last slot, time changes, cancel and try again | Availability and persisted status with synthetic users |
| Media or AI workflow | Missing input, cancellation, retry and timeout | Valid output file, duration, dimensions, latency and provenance |

## Make one measurable improvement

Choose observed friction, such as a total that disappears when a user pastes currency, focus lost after a dialog, or a hidden action on narrow screens. Record a failing input on the original. Implement the smallest useful correction, include a counterexample that must still fail and rerun unaffected paths. Measure e.g. steps removed, cases newly accepted, overflow removed or keyboard reachability. Avoid invented claims about revenue, satisfaction, accessibility compliance or speed.

## Check quality beyond pixels

- Test visible focus, keyboard order, Escape, accessible names and status feedback. Inspect at text zoom and with reduced motion. Browser snapshots do not certify accessibility. Use manual review for semantics, screen readers and touch ergonomics.
- Compare motion at the same frame rate. Look at acceleration, direction under reversal and stability after interrupted clicks. CSS transition lists may include unused values. Use rendered frames for evidence.
- Compare prominent regions with matched crops as well as the full view. Verify assets separately. Check that alignment holds when translated text wraps or fonts finish loading. Treat tiny changes to a price, sign or disabled action as critical regardless of pixel area.
- Verify build and test commands on a clean run. Keep production code independent of the replay, expected values and reference server. Return any remaining limits explicitly.
