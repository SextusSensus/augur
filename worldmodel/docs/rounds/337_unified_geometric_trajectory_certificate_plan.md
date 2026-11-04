# Round 337 preregistration: unified geometric trajectory certificate

Rounds 335 and 336 separately certify external obstacles and self-collision. Add
one native, fail-closed transaction that evaluates both from the same robot model,
trajectory, cover level, obstacle beliefs, and self-collision matrix, returning a
single proposal decision plus both immutable subcertificates.

The unified decision is

`safe = external_safe AND self_collision_safe`.

It must report which domain blocks the proposal, while preserving each domain's
minimum margin/separation, stable witnesses, cover count, and exact work. If either
subsystem rejects its input or cannot finish, the unified result must contain no
partially admissible proposal. The two subcertificates must share candidate ID,
cover level, sphere count, model/trajectory identity, units, and frames.

The sealed harness must test:

1. all four domain outcomes: both safe, external-only block, self-only block, and
   both blocked, against independent Python composition;
2. exact identity and cover-count agreement across subcertificates;
3. obstacle/link/exemption permutation, trajectory reversal, global-frame
   covariance, candidate isolation, and deterministic domain/witness tie rules;
4. exact external and self work accounting without short-circuiting either domain;
5. nested refinement cannot reverse either unsafe subdecision or unified unsafe;
6. one-domain invalidity, non-finite inputs, matrix errors, capacity/overflow, and
   aliasing fail without partial unified or subcertificate output;
7. fixed-capacity/allocation-free ABI integration while v1-v6 remain intact;
8. warning-clean deterministic SDK builds and empirical maximum-load timing;
9. proposal-only, hardware-false, execution-false authority.

Passing may establish one coherent geometric proposal certificate for declared
linear joint paths. It cannot establish dynamics, torque feasibility, arbitrary
controller paths, perception, ROS2/DDS, hard WCET, hardware safety, deployment
approval, or authority.
