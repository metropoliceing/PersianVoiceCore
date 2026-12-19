import json
import unicodedata
from pathlib import Path
def normalize(text):
    return unicodedata.normalize("NFC",text).translate(str.maketrans("يك","یک")).replace("\u200c"," ").strip()
def select_terms(root, domain, budget=600):
    if budget<0: raise ValueError("negative budget")
    selected=[]
    used=0
    seen=set()
    for path in sorted(Path(root).rglob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip(): continue
            item=json.loads(line)
            if item.get("review_status")!="approved": continue
            if item["domain"]!=domain and not item["domain"].startswith(domain+"."): continue
            term=normalize(item["canonical"])
            cost=len(term)+(2 if selected else 0)
            if term not in seen and used+cost<=budget:
                selected.append(term); seen.add(term); used+=cost
    return "، ".join(selected)
