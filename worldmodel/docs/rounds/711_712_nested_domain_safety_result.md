# Rounds 711–712 nested-domain safety result

Round 711 trained six state-conditioned hard-fallback safety gates. Each gate excluded one entire physical seed domain and was evaluated only on that domain. The frozen correction ensemble was unchanged. Gate training used structured state, actions, task geometry, residual magnitude, and per-node ensemble disagreement.

Four outer domains passed all five physical gates at the preregistered 0.5 fallback threshold. Domain 1 passed four of five because overall quaternion error increased from 0.000469 to 0.000491. Domain 5 passed four of five because Peg improved only one of three task metrics. The complete result was independently verified with 13 of 13 checks (`bfcb85ebb30356655d03c0f93d30d4f3910a1e88d20be5bd2020dbde06dcdab9`).

Round 712 selected a conservative threshold for each outer gate using only out-of-domain predictions from the other five domains. Five of six outer domains then passed all five gates. Domain 1 remained the sole failure: state and utility improved, every task improved at least two metrics, but overall quaternion error increased slightly from 0.000468801 to 0.000474048. The result therefore remains rejected and fresh evaluation is forbidden.

The remaining failure is field coupling, not broad physical reasoning failure. One scalar safety decision controls both orientation and non-orientation correction. Round 713 preregisters separate hard fallback decisions for those fields. Because the existing six domains have now informed architecture selection, three new domains are required for unbiased training-only validation.

Verified research-to-product progress remains 60%. No evaluation record entered training, protected Round 684 remains unopened, and no hardware was dispatched.
