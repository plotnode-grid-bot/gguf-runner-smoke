# E6 requirements (5 real REQs from GRID decisions, verbatim-ish)

REQ-1 (D-029 item 6): Installing a plugin that brings its own rule pack needs the FLYNN KEY (the Owner's Touch ID approval). A plugin with no rules installs without a press. This is added to the approval-frequency watch.

REQ-2 (D-030 item 4): Plugin permissions use a job-sized capability manifest. Default-deny, with no hard bans. Basic doors open automatically. Extra doors (network to named hosts, files, etc.) are shown on an install card with a reason and need the FLYNN KEY.

REQ-3 (D-030 item 6 + D-008): Removing a permission from a plugin or other tool needs no approval (least-usable credentials always: if a permission isn't needed, it gets removed). Separately, changing, narrowing or removing anything accepted in the codebase, CI or rules needs the FLYNN KEY.

REQ-4 (D-035): A pull request that touches guarded paths merges only with BOTH (1) a valid FLYNN KEY card for the exact head commit and (2) the Owner's approval of the GitHub environment `guard-approve`. There is no time delay. The card shows whether a change is "weakening" as information only.

REQ-5 (P2): Every captured idea must end in exactly one of four states: built; deferred with a reason; rejected by the Owner; merged into another ID. CI lists anything stuck or orphaned.
