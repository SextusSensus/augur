# Round 616 amendment: sealed action-conditioned minimax bridge

Status: preregistered before bridge implementation  
Additional target ABI: v262

ABI v259 and v260 correctly seal their exogenous obstacle sets. Mutating a v259
scenario with an ABI v261 contact result would invalidate its certificate and erase
the distinction between observed/exogenous motion and action-caused motion. Round
616 therefore adds ABI v262 as an explicit join rather than weakening either prior
contract.

ABI v262 must reconstruct the complete ABI v260 matrix and ABI v261 coupled
transition, join candidates by action identity, and recompute for every
candidate-scene pair

\[
J(a,s)=J_{scene}(a,s)+w_g\,d(x_{object}^{+}(a),x_g).
\]

The robust action minimizes \(\max_s J(a,s)\). An unresolved coupled transition, a
replan in any retained scene, missing action identity, incomplete matrix, or tie
causes abstention. The bridge is analysis-only and cannot authorize execution.
