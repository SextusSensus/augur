# Round 266 Plan: Budgeted Polynomial-Work Passive Impact

Round 265 accepts a globally passive simultaneous normal-impact law, but its
exact active-set LCP enumerates `2^m` modes. That is a scientific reference, not
a deployable contact backend. Round 266 preregisters a separate iterative backend
without modifying Round 265 or its evidence.

For the same spatial assembly `A=J M^-1 J^T` and full velocity `u=Jq`, solve

`0 <= lambda_c perpendicular to A lambda_c + u >= 0`

by deterministic projected Gauss-Seidel over a CSR representation. Each sweep
costs exactly the recorded number of stored matrix terms. A fixed term budget
must produce either a certified solution or an abstention with no impulse and no
post-state. Certification records projected, primal, dual, and complementarity
residuals; an uncertified iterate is never exposed as physical output.

For a certified compression solution, retain Round 265's single global expansion
scale in `[1,1+e]`, capped by every component with `(A lambda_c)_i<0` so that
`u+alpha A lambda_c>=0`. Recompute direct and analytic energy change. The
analytic passivity claim is accepted only when the numerical compression work
identity is within the preregistered tolerance; otherwise abstain rather than
convert approximate optimization error into an energetic claim.

Preregister: exact agreement with Round 265 through eight contacts; compression
certificate, final nonpenetration, energy identity and no positive energy;
single-pair reduction; contact/body/world equivariance; internal wrench
cancellation; deterministic replay; low-budget abstention with no partial state;
term accounting; 16/32/64-contact sparse chains beyond practical enumeration;
and nongranting authority. Large dense graphs, simultaneous friction, collision
discovery, hardware, and runtime authority remain outside scope.
