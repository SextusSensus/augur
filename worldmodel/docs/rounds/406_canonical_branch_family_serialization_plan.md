# Round 406 preregistration: canonical branch-family serialization

## Objective

Define a deterministic pointer-free encoding for each external ABI v66 branch-family
replay object so ABI v68 content references can be stable across host layout and
endianness, not merely within one native process.

## Dependency-audit amendment

Implementation audit found that ABI v66 recursively embeds certificates through

`66 -> 64 -> 63 -> 62 -> 61 -> 60 -> 59 -> 58 -> 57 -> 56 -> 55 -> 54 -> 53 -> 52 -> 51 -> 50`.

ABI v50 is the first self-contained certificate root on this path. Therefore a direct ABI
v66 encoder would still hide native-layout dependencies in its children and would not meet
this plan's portability claim. Round 406 implements canonical ABI v50 as the required base
layer. ABI v51 through v66 must then be composed bottom-up over typed canonical references.
The full original objective remains open after this round.


## Mathematical contract

For branch-family logical object `b`, define canonical encoding `E_66(b)` over its request,
guard geometry, transition identities, and complete replay-relevant certificate semantics.
The portable content identity becomes

`id(b) = H(E_66(b))`,

and an ABI v68 node reference is valid only if its declared identity equals the digest of
the decoded, replay-validated logical object. Shared local certificates must be represented
by typed references rather than duplicated native struct images.

## Gates

1. enumerate every semantic ABI v66 request, guard, transition, and certificate field;
2. define versioned little-endian, pointer-free, exact-length records with active counts;
3. replace request/input pointers by typed content references with explicit object kinds;
4. canonicalize IEEE-754 binary64 fields by exact bit pattern and reject unsupported
   encodings, NaNs, infinities, and noncanonical signed zero where physics forbids them;
5. decode with bounds, type, ABI, count, and reference-resolution checks;
6. replay decoded objects and require byte-equivalent logical ABI v66 results;
7. prove independent-allocation and decode-encode byte idempotence;
8. demonstrate portable branch-family IDs bind ABI v69 tree references without native
   address, padding, alignment, or endianness dependence;
9. report complete object-graph bytes and working memory without claiming arbitrary
   compression;
10. deterministic fixed-buffer C17/package API and false execution authority.

## Claim boundary

Passing will establish canonical representation for the supported ABI v66 branch-family
object graph. It will not prove cryptographic authenticity, serialize unsupported earlier
certificate kinds, eliminate replay working memory, discover branches, select paths,
approve hardware, deliver commands, or authorize execution.
