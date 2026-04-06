"""Test simplificado para diagnosticar timeout."""
import requests
import json
import time

# Payload mínimo válido
payload = {
    "estimation_id": "TEST-SIMPLE-001",
    "project_name": "Test simple",
    "client_name": "Cliente Test",
}

print("=" * 80)
print("TEST SIMPLIFICADO: POST /poc/estimate")
print("=" * 80)
print(f"\nPayload: {json.dumps(payload, indent=2, ensure_ascii=False)}")
print()

try:
    start = time.time()
    response = requests.post(
        "http://localhost:8000/poc/estimate",
        json=payload,
        timeout=60
    )
    elapsed = time.time() - start
    
    print(f"Status Code: {response.status_code}")
    print(f"Tiempo: {elapsed:.1f}s")
    print()
    
    if response.status_code == 200:
        print("[OK] Request exitoso!")
        result = response.json()
        print(f"Estimation ID: {result.get('estimation_id')}")
        print(f"Project Type: {result.get('solution_profile', {}).get('project_type')}")
    else:
        print(f"[ERROR] Status {response.status_code}")
        try:
            error_detail = response.json()
            print(json.dumps(error_detail, indent=2, ensure_ascii=False))
        except:
            print(response.text[:500])

except requests.exceptions.Timeout:
    elapsed = time.time() - start
    print(f"[ERROR] TIMEOUT después de {elapsed:.1f}s")
except Exception as e:
    print(f"[ERROR] {e}")
