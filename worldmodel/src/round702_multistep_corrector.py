from pathlib import Path
from .round700_multistep_corrector import Round700MultistepCorrector
class Round702MultistepCorrector(Round700MultistepCorrector):
 def __init__(self,root:Path):super().__init__(root,"build-round702-aggregated-multistep-training")
__all__=["Round702MultistepCorrector"]
