# Unmatched Initial Transition Gives a Cryptic IndexError

## Summary

If the event on an initial transition in the `.xsm` file has no connector of the same name
in the `.mls` file, Flatland crashes with a traceback ending in `IndexError: list index out
of range`. Nothing in the output names the event, the state, or the layout file.

Recommendation: check for the missing connector in `xuml_statemachine_diagram.py` and report
it the way unmatched normal transitions are already reported. The patch below was tested on a
scratch copy. No Flatland source has been changed.

**Status (December 30, 2026):** open, deferred to the next Flatland upgrade. It is not fixed in the
3.0.5 release. See `next_upgrade.md` for the rest of the list.

---

## How it happened

December 29, 2026, generating the Multi Lane Maneuver state machine diagram. The creation
event had been renamed in the model but not in the layout:

| File | Line |
|------|------|
| `mlm.xsm` | `Initiate > Set maneuver direction` |
| `mlm.mls` | `+Get into lane : t\|Set maneuver direction` |

Both files parse, so the mismatch only shows up when the connectors are drawn. The traceback
suggested a problem in the state model, but the layout was what needed fixing.

---

## Cause

`src/flatland/xuml/xuml_statemachine_diagram.py`, line 128 (source version 3.0.4; the
installed 3.0.1 has the same line):

```python
it_place = [t for t in cp_dict[state_block.state.name] if t['cname'] == evname][0]
```

When no connector matches, the list is empty and `[0]` fails. The lookup for normal
transitions (lines 152-158) already catches this and prints
`Model event [...] does not name any connector in layout.`

Two related weaknesses:

- **Line 131**, the deletion transition lookup, has the same unguarded `[0]`. It fails if a
  deletion state has some connector in the layout, but no single-ended one.
- **Line 128** doesn't check that the match is a single-ended connector. If the same event
  also labels a normal transition out of the initial state, the wrong one can be picked.

---

## Resulting message

```
Flatland: ERROR - Initial transition event [Initiate] into state [Set maneuver direction] has no matching connector in the layout.
    Model:  mlm.xsm
    Layout: mlm.mls
    Single-ended connectors found on this state: [Get into lane]
    Expected something like: +Initiate : t|Set maneuver direction
    If the event was renamed in the model, rename it in the layout to match.
```

Listing the connectors that *were* found puts the old and new names side by side, which makes
a rename easy to spot.

---

## Recommended change

```diff
--- a/src/flatland/xuml/xuml_statemachine_diagram.py
+++ b/src/flatland/xuml/xuml_statemachine_diagram.py
@@ -125,10 +125,15 @@
                     else:
                         cname = evname
                     # Find the initial transition specification in the state's transitions
-                    it_place = [t for t in cp_dict[state_block.state.name] if t['cname'] == evname][0]
+                    it_place = next((c for c in state_place if c.get('ustem') and c.get('cname') == evname), None)
+                    if not it_place:
+                        cls.missing_unary_exit(state_name=state_block.state.name, state_place=state_place,
+                                               evname=evname)
                     cls.draw_initial_transition(event_name=cname, cplace=it_place)
                 if state_block.state.deletion:
-                    it_place = [tp for tp in state_place if tp.get('ustem')][0]
+                    it_place = next((c for c in state_place if c.get('ustem') and not c.get('cname')), None)
+                    if not it_place:
+                        cls.missing_unary_exit(state_name=state_block.state.name, state_place=state_place)
                     cls.draw_deletion_transition(cplace=it_place)
                 # TODO: No creation states anymore, need to handle initial transitions
                 if state_block.transitions:
@@ -161,6 +166,27 @@
 
         cls.logger.info("Rendering the Canvas")
         cls.flatland_canvas.render()
+
+    @classmethod
+    def missing_unary_exit(cls, state_name: str, state_place: List[Dict], evname: str = None):
+        """Report an initial or deletion transition that has no matching connector in the layout, and exit"""
+        if evname:
+            problem = f'Initial transition event [{evname}] into state [{state_name}]'
+            expected = f'+{evname} : t|{state_name}'
+        else:
+            problem = f'Deletion transition from state [{state_name}]'
+            expected = f'b|{state_name}'
+        found = [c.get('cname') or '<unnamed>' for c in state_place if c.get('ustem')]
+        found_text = ', '.join(f'[{n}]' for n in found) if found else 'none'
+        cls.logger.error(
+            f'{problem} has no matching connector in the layout.\n'
+            f'    Model:  {cls.xuml_model_path}\n'
+            f'    Layout: {cls.flatland_layout_path}\n'
+            f'    Single-ended connectors found on this state: {found_text}\n'
+            f'    Expected something like: {expected}\n'
+            f'    If the event was renamed in the model, rename it in the layout to match.'
+        )
+        sys.exit(1)
 
     @classmethod
     def draw_deletion_transition(cls, cplace):
```

One behavior change: the deletion lookup now requires an *unnamed* single-ended connector, so
that it can't pick up an initial transition's connector by mistake. A layout that puts a name
on a deletion connector was accepted before (the name was not drawn) and is now an error.

---

## Testing

Run against a scratch copy of the 3.0.4 source, using the installed environment's parsers
(xsm-parser 1.0.0, mls-parser 0.0.7):

| Case | Before | After |
|------|--------|-------|
| Initial event renamed in model only | IndexError | Clear error, exits |
| Initial connector missing, state has other connectors | IndexError | Clear error, exits |
| Deletion connector has a name | Accepted | Clear error, exits |
| `transfer`, `door`, `cabin`, `asl`, `floor-service`, `R53` | Render | Byte-identical SVG |

Rechecked on December 30, 2026 against 3.0.5 with xsm-parser 1.2.0:

- The patch still applies cleanly, and the line numbers above are still correct.
- Changing `+Execute` to `+Old name` in a copy of `transfer.mls` gives the IndexError in 3.0.5 and
  the clear error with the patch.
- With the patch, the full pytest suite passes (187 tests) and every test SVG is byte-identical.

No regression test has been written yet. One would be worth adding: a small layout
with a misnamed initial event, checking for `SystemExit` and for the event name in the log.

---

## Decision needed

Should a name on a deletion connector become an error, as the patch does, or still be accepted?

---

## Related gap, not covered by the patch

If a state has **no** connectors starting from it in the layout, the `except KeyError: continue`
at line 116 skips it silently. A missing initial or deletion transition is then left off the
diagram with no message. For example, deleting `b|Successful multi lane maneuver` from
`mlm.mls` still produces a PDF, just without the final pseudo-state.

Suggested follow-up (not tested): log a warning there if the state is an initial or deletion
state or has transitions. Also warn about layout connectors that match nothing in the model,
as `xuml_classdiagram.py` already does for relationships (lines 127-132).
