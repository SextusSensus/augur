# Round 616 action-conditioned coupled scene transition: sealed progress

Status: sealed on 2026-08-17  
ABIs: v261 transition / v262 minimax bridge  
Package version: 2.21.0

ABI v261 makes world evolution depend on the robot action. From one declared
two-sphere rigid-body scene, avoid, contact/push, and stop produce distinct futures.
It analytically finds swept contact, resolves a normal and Coulomb-bounded tangential
impulse, updates both bodies, and records momentum, energy, uncertainty, and causal
lineage. ABI v262 preserves the seals on exogenous ABI v259/v260 evidence, reconstructs
both lower chains, and recomputes minimax costs from scene risk plus the action-caused
object outcome.

## Verification

- Strict MSVC warning-as-error full build passes; all registered tests pass 361/361.
- Focused ABI v249--v262 moving-world reasoning chain passes 41/41.
- Avoid, push, and stop yield no-contact, contact, and no-contact respectively from
  one state; push contact occurs at the analytical time of 1 s.
- For masses 2 kg and 1 kg at zero restitution, the normal impulse is exactly 2/3
  N s and both post-impact x velocities are exactly 2/3 m/s.
- Total linear momentum residual is below 1e-12 kg m/s; kinetic energy decreases by
  exactly 1/3 J. A tangential challenge remains inside the Coulomb impulse cone.
- Action order is byte-canonical; common time translation and proper rigid-frame
  rotation preserve the physical result.
- Increased position uncertainty converts the nominal push contact to unresolved and
  never authorizes it.
- ABI v262 joins three action identities across all 32 scenes, selects push only when
  its causal object-goal improvement beats its worst scene cost, abstains on a broad
  tie, and removes uncertain push from the robust set.
- Missing/invalid mass, restitution, action identity, target identity, certificate
  tampering, and output aliases fail atomically.
- Installed exported-symbol C consumer builds with warnings as errors and runs from
  the relocatable package.
- All 261 installed public headers match source; nine source headers remain internal.
- ABI v261 header SHA-256:
  `05FE285130B89A252F5F17CCDA03A0C1E24C0499A1B13DB1C28946592D02E881`.
- ABI v262 header SHA-256:
  `B65870B8F9D7853FB09F664085C456618DD25CE333486B0C29572FE4DE94F1C2`.
- Metadata reports package 2.21.0 and action-conditioned ABIs v261/v262.

Score change: scientific direction 90% -> 91% (+0.05), robot physics 79% -> 82%
(+0.36), causal search 89% -> 93% (+0.32), multi-object dynamics 84% -> 88%
(+0.40), end-to-end benchmarks 99% -> 100% (+0.04), and onboarding 92% -> 93%
(+0.02). Overall moves from 80.38% to **81.57%** (public shorthand 82%). Actual
training remains 2%; the production-candidate milestone remains uncertified.

This establishes a nominal translational two-sphere contact model and a sealed causal
decision join—not rotational impact/spin, interval-valued contact outcome enclosure,
multiple simultaneous contacts, articulated/deformable response, learned dynamics,
calibrated probability, universal physics, safety certification, real-time control,
hardware validation, controller authority, or execution.
