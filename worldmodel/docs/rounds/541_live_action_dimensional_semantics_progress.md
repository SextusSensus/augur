# Round 541 live action dimensional semantics: sealed evidence

Round 541 is sealed.

ABI v204 assigns every live action channel an explicit dimension and binds that
descriptor to the exact ABI v202 semantic relation, ABI v199 materialization and
interface, ABI v198 canonical coordinate, and ABI v186 adapter mapping. The new
canonical newton code is distinct from the existing metres-per-second code, so linear
force cannot be accepted through accidental integer equality. Torque, force,
normalized gripper commands, and virtual opaque controls remain distinct.

Descriptors are resolved by target channel identity, independent of registry order.
A missing descriptor causes explicit abstention; malformed or duplicate registries
reject atomically. Robot and virtual fixtures exercise a nontrivial permutation,
numeric-code collision, torque/force swap, relabeling, missing and duplicate entries,
physical opaque misuse, trailing data, substitution, aliasing, and determinism.

Complete suites pass 225/225 on Windows and 226/226 on Ubuntu 24.04 Linux. Independent
installed consumers report ABI v204; all 203 installed public headers match source on
both platforms. The certificate proves dimensional identity only. It grants no unit-
conversion, calibration, dynamics, actuator, collision, controller, hardware, safety,
deployment, runtime, or execution authority.
