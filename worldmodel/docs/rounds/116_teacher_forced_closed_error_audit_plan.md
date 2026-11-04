# Round 116 Plan: Teacher-Forced Versus Closed Error Audit

Date preregistered: 2026-08-09  
Status: population, depths, metrics, and classification frozen; no trajectories run

Round 116 is diagnostic. It performs no training, fitting, hyperparameter
selection, controller execution, or threshold relaxation. The accepted Round
113 checkpoint is evaluated on complete ten-action simulator trajectories at
depths 4, 8, and 10.

For each initial geometry, velocity, friction, and candidate program, the
simulator records true object and robot state plus cumulative impulse at every
chunk boundary. Two predictions share the same initial condition, actions,
latent, checkpoint, and terminal truth:

- **teacher-forced:** the audited chunk starts from the true simulator state at
  the preceding boundary; its prediction is combined with the true prior
  displacement and impulse;
- **closed:** all chunks up to the audited depth are composed from the model's
  own predicted object state and analytic robot command kinematics.

Physical aggregate error, coordinate RMSE, analytic ranking regret, and rank
correlation are reported at every depth for source, held-out velocity, held-out
friction, and their joint intersection. Depth 4 must be numerically identical
between modes. No external partition is read for selection because no selection
exists.

The preregistered diagnosis is:

1. **closed-state distribution failure** when teacher-forced depth-10 physical
   error is at most 1.5 times depth-4 error and closed error is at least 1.25
   times teacher-forced error at depth 8 or 10;
2. **shared horizon representation failure** when teacher-forced depth-10 error
   exceeds 1.5 times depth-4 error;
3. **ranking-only composition failure** when neither physical condition holds
   but closed ranking materially degrades;
4. **unresolved** otherwise.

Passing this round accepts only an exact reproducible diagnosis. It cannot
accept recursive prediction, control, hardware, safety, or deployment authority.
