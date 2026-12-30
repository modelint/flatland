# Next Flatland Upgrade

Status and starting list for the next round of work, as of December 30, 2026.
More issues are still to be written up before any of this starts.

## Where things stand

- **Released:** 3.0.5, on PyPI and tagged `v3.0.5`. `main` is at the release and work continues on `refine`.
- **Environments:** the dev environment (`Flatland312`) and the `flatland` command environment both have
  xcm-parser 0.4.0 and xsm-parser 1.2.0. The command runs Flatland 3.0.5.
- **Tests:** 187 pass.

## What changed in 3.0.5

- xcm-parser 0.4.0 or later is required, so class models that contain descriptions can be drawn.
  The descriptions are not drawn. Covered by `tests/test_descriptions_cd.py`.
- Tree connector stems are drawn in layout sheet order, so an unchanged drawing yields an unchanged SVG.
- The state machine test models use the xsm 1.0 grammar, and xsm-parser 1.0 or later is required.

## Open items

1. **Unmatched initial transition gives an IndexError.** See `unmatched_initial_transition_error.md`. A patch is
   ready and passes the suite. It needs a regression test and a decision about named deletion connectors.
2. **State machine elements left off without a message.** A state with no placement in the layout, or an initial or
   deletion transition on a state with no connectors, is omitted silently and the tests still pass. Layout
   connectors that match nothing in the model aren't reported either.
3. **None of the 29 models in `reference_examples` parse** with the current parsers.
   - The 23 `.xmm` class models use an old format. The four checked lack the required `domain` header.
   - The 6 `.xsm` state models (`atc/atc`, `atc/duty_station`, `road/mlm`, `road/dlc`, `elevator/door`,
     `elevator/asl`) use the old events grammar. Each event must be classified as an interaction or completion event.
   - Users aren't affected: the example that `flatland -E` creates does parse.
4. **Most drawing tests only catch crashes**, since they end in `assert True`. Now that SVG output is consistent, they
   could compare each SVG with the committed one. Font differences between machines might need some thought.

## Not written up yet

Add the remaining issues here, or as separate files in this folder.

## Release reminder

`bumpversion` commits whatever is staged along with the version bump, so commit or unstage other work first.
