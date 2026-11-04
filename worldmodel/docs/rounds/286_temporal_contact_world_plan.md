# Round 286 preregistration: temporal contact world

## State and lifecycle

Define a temporal world state containing rigid bodies, elastoplastic contact
memory, step, time, and the last active contact identities. At each observation:

- retained identities preserve constitutive memory and are transported by the
  certified solver into the observed tangent frame;
- new identities begin in the separate zero-memory state;
- absent identities are explicitly released and removed;
- reordered observations are reconciled by identity, not list position;
- an empty contact population performs certified free rigid-body evolution.

The transition is atomic: routing or certificate failure returns no next world
state and cannot partially age contacts or advance bodies.

## Evidence

Test multi-step moving normals/points, birth and death, full separation and
re-entry, observation reordering, stored-energy/dissipation accounting, replay,
frame equivariance, and injected solver failure. Passing demonstrates temporal
contact-state reasoning from structured observations, not contact perception
from pixels/sensors or hardware execution.
