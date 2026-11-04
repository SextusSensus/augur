# Round 296 preregistration: corrected scenario-robust planning

Freeze Round 295 evidence and the robust planner source. Replace only the invalid
hard-coded action sequence with semantic requirements: the robust optimum must
differ from the nominal optimum and have strictly lower worst-case cost when both
are evaluated over the same full scenario set.

Replay full 81-leaf enumeration, all-scenario terminal predictions, exact
edge/scenario counts, scenario/action order, frame covariance, determinism,
live-world isolation, any-scenario failure pruning, and nongranting authority.
