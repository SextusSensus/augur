# Rounds 702–703 counterfactual multistep result

Round702 expanded multistep training coverage successfully, but Round703 rejected unconditional terminal correction. Verified research-to-product progress remains 60%, Round704 is forbidden, and Round684 remains unopened.

Round702 collected 2,304 training-only terminal branches from 36 fresh initial states. Each state used eight feasible first actions and eight feasible second actions per first successor. Reset and first-successor replay errors were exactly zero. Collection verification passed 14 of 14 checks.

The new pairs were aggregated with 504 selected-policy sequences. An initial aggregation attempt was correctly blocked because simulator utilities had been down-cast. After preserving source utilities bit-exactly, aggregation verification passed 12 of 12 checks over 2,808 sequences.

Three relational multistep members trained for 18,000 fixed optimizer steps. Training verification passed 12 of 12 checks. Architecture, loss coefficients, and optimization were unchanged from Round700; counterfactual coverage was the controlled change.

On 252 new Round703 sequences, unconditional correction worsened every overall metric: state MAE 0.025752 to 0.025889, utility error 0.312803 to 0.347705, and quaternion error 0.003945 to 0.004093. PickCube improved state and utility, PushCube improved none, and PegInsertion improved only state. The model passed 1 of 5 gates. Independent verification passed 15 of 15 evidence checks.

This rejects unconditional residual application, not the existence of useful residual information. Pick improvements show the correction can help in some regimes. Push and Peg failures show that applying its full correction everywhere introduces bias, especially in task-critical pose fields. The next hypothesis is out-of-fold selective shrinkage: train correction models excluding each fold, use their held-out predictions to train a shared gate, and make that gate choose node-wise correction strength from predicted residual magnitude, ensemble disagreement, task geometry, actions, and task identity. Evaluation records remain forbidden.

