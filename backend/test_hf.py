import requests, base64, os, sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from dotenv import load_dotenv
load_dotenv()

HF_API_KEY = os.getenv('HF_API_KEY')
HF_URL = 'https://router.huggingface.co/hf-inference/models/black-forest-labs/FLUX.1-schnell'

print(f"HF key: {HF_API_KEY[:15] if HF_API_KEY else 'MISSING'}")

def generate_one_image(prompt):
    try:
        resp = requests.post(
            HF_URL,
            headers={'Authorization': f'Bearer {HF_API_KEY}', 'Content-Type': 'application/json'},
            json={'inputs': prompt.strip()[:400], 'parameters': {'width': 832, 'height': 520}},
            timeout=120,
        )
        print(f"  [{prompt[:20]}] status={resp.status_code} type={resp.headers.get('Content-Type')} size={len(resp.content)}")
        if resp.status_code == 200 and 'image' in resp.headers.get('Content-Type', ''):
            mime = resp.headers.get('Content-Type', 'image/jpeg').split(';')[0]
            b64  = base64.b64encode(resp.content).decode('utf-8')
            return f'data:{mime};base64,{b64}'
        else:
            print(f"  ERROR body: {resp.text[:300]}")
    except Exception as e:
        print(f"  EXCEPTION: {type(e).__name__}: {e}")
    return None

prompts = [
    'a cat sitting on a chair, cinematic lighting',
    'a dragon flying over a castle, ultra detailed',
    'a sunset over the ocean, vibrant colors',
]

print(f"\nTesting {len(prompts)} images in parallel...")
results = [None] * len(prompts)
with ThreadPoolExecutor(max_workers=3) as ex:
    futures = {ex.submit(generate_one_image, p): i for i, p in enumerate(prompts)}
    for future in as_completed(futures):
        idx = futures[future]
        try:
            results[idx] = future.result()
        except Exception as e:
            print(f"  Future exception [{idx}]: {e}")

print("\nResults:")
for i, r in enumerate(results):
    print(f"  Image {i+1}: {'OK - ' + str(len(r)) + ' chars' if r else 'FAILED - NULL'}")

all_ok = all(r for r in results)
print(f"\n{'ALL IMAGES OK' if all_ok else 'SOME IMAGES FAILED'}")
