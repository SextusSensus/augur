@README.md

Augur's outputs are humanoid robot training data. Read "What it is for" in README.md before changing any importer, worker or export, and follow its rules.

Before designing or changing anything here, invoke all of these skills with the Skill tool, and name them in any subagent or workflow prompt you write so those agents load them too:
- anthropic-skills:embodied-ai-advisor: what the data trains, LeRobot export, honest claims
- anthropic-skills:xr-engineer: frames, gravity, scale, time sync, calibration, Mentra and iPhone capture
- anthropic-skills:policy-engineer: action representation, rates, normalisation, validity masks
- anthropic-skills:sim-eval: scenes as sim evaluations, measurable reality gap
- anthropic-skills:runtime-safety: per-sample confidence, data for out-of-distribution checks
- anthropic-skills:autonomy-ops: ROS2 frames (REP-103/105), tf, bag conventions, replay
- anthropic-skills:autonomy-planner: maps and task segments that planners can use
