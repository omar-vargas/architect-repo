"""
Test para verificar que todas las respuestas del JSON estén en español.
"""
import json
import sys
import requests
from datetime import datetime

# Configure UTF-8 output
sys.stdout.reconfigure(encoding='utf-8')

# Test payload simplificado
payload = {
    "estimation_id": "TEST-SPANISH-001",
    "project_name": "Sistema de Gestión de Inventarios",
    "client_name": "Cliente de Prueba S.A.",
    "sector": "retail",
    "business_drivers": [
        "Mejorar control de inventario",
        "Reducir pérdidas por desabastecimiento"
    ],
    "technical_drivers": [
        "Automatizar procesos manuales",
        "Integrar con sistema ERP existente"
    ],
    "constraints": [
        "Presupuesto limitado",
        "Plazo de 3 meses"
    ],
    "requirements_summary": "Sistema web para gestión de inventarios con integración a ERP y reportería en tiempo real.",
    "existing_systems": [
        "ERP SAP",
        "Sistema de ventas POS"
    ],
    "expected_scale": "100 usuarios concurrentes, 50,000 productos"
}

def test_spanish_output():
    """Test que las respuestas estén en español."""
    print("\n" + "="*80)
    print("🧪 TEST: Verificación de Salida en Español")
    print("="*80 + "\n")
    
    url = "http://localhost:8000/poc/estimate"
    
    print(f"📤 Enviando request a: {url}")
    print(f"📋 Proyecto: {payload['project_name']}\n")
    
    try:
        print("⏳ Esperando respuesta (puede tardar 1-2 minutos)...\n")
        
        start_time = datetime.now()
        response = requests.post(url, json=payload, timeout=300)
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        print(f"⏱️  Tiempo de respuesta: {duration:.2f}s")
        print(f"📊 Status Code: {response.status_code}\n")
        
        if response.status_code == 200:
            result = response.json()
            
            print("✅ Request exitoso. Verificando contenido en español...\n")
            
            # Verificar solution_profile
            if "solution_profile" in result:
                profile = result["solution_profile"]
                
                print("📋 SOLUTION PROFILE:")
                
                # Verificar solution_summary
                if "solution_summary" in profile:
                    summary = profile["solution_summary"]
                    print(f"\n  solution_summary (primeros 150 chars):")
                    print(f"  {summary[:150]}...")
                    
                    # Check for English indicators
                    english_indicators = ["the", "and", "for", "with", "this", "that"]
                    found_english = [w for w in english_indicators if f" {w} " in summary.lower()]
                    if found_english:
                        print(f"  ⚠️  POSIBLE INGLÉS detectado: {found_english}")
                    else:
                        print(f"  ✅ Contenido en español")
                
                # Verificar architecture_patterns
                if "architecture_patterns" in profile and profile["architecture_patterns"]:
                    print(f"\n  architecture_patterns:")
                    for i, pattern in enumerate(profile["architecture_patterns"][:2], 1):
                        print(f"\n    Pattern {i}:")
                        print(f"      pattern_name: {pattern.get('pattern_name', 'N/A')}")
                        desc = pattern.get('description', 'N/A')
                        print(f"      description: {desc[:100]}...")
                        rationale = pattern.get('rationale', 'N/A')
                        print(f"      rationale: {rationale[:100]}...")
                
                # Verificar key_differentiators
                if "key_differentiators" in profile and profile["key_differentiators"]:
                    print(f"\n  key_differentiators (primeros 3):")
                    for i, diff in enumerate(profile["key_differentiators"][:3], 1):
                        print(f"    {i}. {diff}")
                
                # Verificar technical_challenges
                if "technical_challenges" in profile and profile["technical_challenges"]:
                    print(f"\n  technical_challenges (primeros 3):")
                    for i, challenge in enumerate(profile["technical_challenges"][:3], 1):
                        print(f"    {i}. {challenge}")
            
            # Verificar workbook_json
            if "workbook_json" in result:
                workbook = result["workbook_json"]
                if "sheets" in workbook:
                    print(f"\n\n📊 WORKBOOK JSON:")
                    print(f"  Total Sheets: {len(workbook['sheets'])}")
                    
                    # Verificar contenido de cada hoja
                    for sheet in workbook["sheets"][:3]:  # Primeras 3 hojas
                        sheet_name = sheet.get("name", "Unknown")
                        rows = sheet.get("rows", [])
                        print(f"\n  Hoja: {sheet_name} ({len(rows)} filas)")
                        
                        if rows:
                            # Mostrar primera fila como ejemplo
                            first_row = rows[0]
                            print(f"    Primera fila (keys): {list(first_row.keys())}")
                            
                            # Verificar valores de texto
                            for key, value in list(first_row.items())[:3]:
                                if isinstance(value, str) and len(value) > 10:
                                    print(f"      {key}: {value[:80]}...")
            
            # Guardar resultado
            output_file = f"runs/test_spanish_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            with open(output_file, "w", encoding="utf-8") as f:
                json.dump(result, f, indent=2, ensure_ascii=False)
            print(f"\n💾 Resultado guardado en: {output_file}")
            
            print("\n✅ TEST COMPLETADO: Verifica el contenido arriba para confirmar español")
            return True
            
        else:
            print(f"❌ ERROR: Status {response.status_code}")
            print(f"Response: {response.text[:500]}")
            return False
            
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_spanish_output()
    sys.exit(0 if success else 1)
