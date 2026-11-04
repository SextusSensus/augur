from pathlib import Path
from huggingface_hub import hf_hub_download

def main()->None:
 root=Path(__file__).resolve().parent;target=root/"models";target.mkdir(exist_ok=True);downloaded=Path(hf_hub_download(repo_id="Qwen/Qwen3-0.6B-GGUF",filename="Qwen3-0.6B-Q8_0.gguf",local_dir=target));print(downloaded.resolve())
if __name__=="__main__":main()
