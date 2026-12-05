"""Optional local NLI verification. No model downloads or remote code."""
import os
from functools import lru_cache
from pathlib import Path

@lru_cache(maxsize=1)
def load_model(directory):
    from transformers import AutoTokenizer,AutoModelForSequenceClassification
    tokenizer=AutoTokenizer.from_pretrained(directory,local_files_only=True,trust_remote_code=False)
    model=AutoModelForSequenceClassification.from_pretrained(directory,local_files_only=True,trust_remote_code=False)
    model.eval()
    labels={int(k):str(v).lower() for k,v in model.config.id2label.items()}
    if set(labels.values())!={"entailment","neutral","contradiction"}:
        raise ValueError("Explicit NLI labels required")
    return tokenizer,model,labels

def verify_claim(claim,evidence,*,predict=None,threshold=0.9):
    if not isinstance(claim,str) or not claim.strip() or len(claim)>2000 or not isinstance(evidence,str) or not evidence.strip() or len(evidence)>12000:
        return {"status":"review_required"}
    if not 0.5<threshold<=1: raise ValueError("Invalid threshold")
    try:
        if predict is None:
            directory=os.getenv("SAARTHI_NLI_MODEL_DIR","")
            if not directory or not Path(directory).is_dir(): return {"status":"verifier_unavailable"}
            import torch
            tokenizer,model,labels=load_model(directory)
            inputs=tokenizer(evidence,claim,return_tensors="pt",truncation=False)
            limit=min(512,model.config.max_position_embeddings)
            if inputs["input_ids"].shape[-1]>limit: return {"status":"review_required"}
            with torch.inference_mode():
                values=model(**inputs).logits.softmax(-1)[0].tolist()
            scores={labels[i]:v for i,v in enumerate(values)}
        else: scores=predict(evidence,claim)
        import math
        if set(scores)!={"entailment","neutral","contradiction"} or any(not math.isfinite(v) or not 0<=v<=1 for v in scores.values()) or abs(sum(scores.values())-1)>0.001: return {"status":"review_required"}
        status="supported" if scores["entailment"]>=threshold else "contradicted" if scores["contradiction"]>=threshold else "review_required"
        return {"status":status,"scores":scores}
    except Exception:
        return {"status":"verifier_unavailable"}
