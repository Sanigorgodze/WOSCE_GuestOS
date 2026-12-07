"""Small menu RAG: Ollama embeddings and exact cosine retrieval in a JSON cache."""
import json, math, hashlib
from functools import lru_cache
from config import BASE_DIR, EMBED_MODEL, OLLAMA_BASE_URL, DEMO_OFFLINE
MENU_PATH=BASE_DIR/'data/menu.json'
CACHE=BASE_DIR/'data/menu_vectors.json'

def documents():
    return [f"{r['name']} | {r['price']} GEL | Ingredients: {r['ingredients']} | Allergens: {r['allergens']} | {r.get('notes','Cross-contact not verified.')}" for r in json.loads(MENU_PATH.read_text())]

@lru_cache(maxsize=1)
def embeddings():
    from langchain_ollama import OllamaEmbeddings
    return OllamaEmbeddings(model=EMBED_MODEL,base_url=OLLAMA_BASE_URL)

def cosine(a,b):
    return sum(x*y for x,y in zip(a,b))/(math.sqrt(sum(x*x for x in a))*math.sqrt(sum(y*y for y in b)) or 1)

def retrieve(query):
    docs=documents()
    if DEMO_OFFLINE:
        words=set(query.lower().split())
        return sorted(docs,key=lambda d:len(words & set(d.lower().split())),reverse=True)[:3]
    key=hashlib.sha256((EMBED_MODEL+'\n'+'\n'.join(docs)).encode()).hexdigest()
    try: cached=json.loads(CACHE.read_text())
    except (OSError,ValueError): cached={}
    if cached.get('key')!=key:
        cached={'key':key,'vectors':embeddings().embed_documents(docs)}
        # Cache is optional; concurrent cache writes are harmless to retrieval.
        try: CACHE.write_text(json.dumps(cached))
        except OSError: pass
    q=embeddings().embed_query(query)
    return [d for _,d in sorted(zip([cosine(q,v) for v in cached['vectors']],docs),reverse=True)[:3]]

if __name__=='__main__':
    print('\n'.join(retrieve('pizza price')))
