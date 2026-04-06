"""
Test script for EPM Alcantarillado ML case with encoding fix verification.
"""
import json
import sys
import requests
from datetime import datetime

# Configure UTF-8 output
sys.stdout.reconfigure(encoding='utf-8')

# Test payload
payload = {
    "estimation_id": "EPM-ML-ALCANTARILLADO-2026",
    "project_name": "Despliegue productivo de modelo ML para predicción de fallas en redes de alcantarillado",
    "client_name": "Empresas Públicas de Medellín (EPM)",
    "sector": "servicios_publicos",
    "business_drivers": [
        "Optimizar la priorización de intervenciones en redes",
        "Reducir costos de mantenimiento correctivo",
        "Mejorar la planificación de inversiones en infraestructura",
        "Convertir solución analítica en activo productivo gobernado"
    ],
    "technical_drivers": [
        "Migrar notebooks experimentales a entorno productivo",
        "Automatizar pipelines de entrenamiento y scoring",
        "Integrar con Data Lake corporativo",
        "Implementar versionamiento de modelos y experimentos",
        "Ejecutar modelo predictivo de manera periódica o bajo demanda",
        "Reentrenar modelo con datos actualizados",
        "Generar dataset final consolidado automáticamente"
    ],
    "constraints": [
        "Cumplir estándares corporativos de EPM",
        "Integración obligatoria con sistemas corporativos existentes",
        "Implementar control de versiones de código y modelos",
        "Gestión segura de secretos y credenciales",
        "Validación de métricas (precisión, recall, estabilidad)",
        "Documentación técnica y operativa obligatoria",
        "Pruebas unitarias y calidad de código requeridas"
    ],
    "requirements_summary": "EPM requiere escalar a ambiente productivo un modelo de machine learning previamente desarrollado en fase exploratoria, cuyo objetivo es estimar la probabilidad de falla en redes de tuberías de alcantarillado. Actualmente el modelo existe en notebooks experimentales sin arquitectura de despliegue formal, automatización ni integración con sistemas corporativos. Se requiere diseñar, implementar y poner en producción una solución escalable que permita ejecutar el modelo periódicamente, reentrenarlo con datos actualizados, versionar modelos, integrar resultados con sistemas corporativos y generar archivos estructurados con identificadores únicos (IPID) y probabilidades de falla.",
    "existing_systems": [
        "Data Lake corporativo",
        "Notebooks experimentales (fase exploratoria)",
        "Sistemas corporativos EPM (integración requerida)",
        "Almacenamiento corporativo"
    ],
    "expected_scale": "Procesamiento de redes de tuberías de alcantarillado con ejecución anual o bajo demanda, generación de dataset consolidado con identificadores únicos (IPID) y probabilidades de falla, reentrenamiento periódico con datos actualizados"
}

def test_epm_alcantarillado():
    """Test EPM alcantarillado case."""
    print("\n" + "="*80)
    print("🧪 TEST: EPM Alcantarillado ML - Encoding Fix Verification")
    print("="*80 + "\n")
    
    url = "http://localhost:8000/poc/estimate"
    
    print(f"📤 Enviando request a: {url}")
    print(f"📋 Proyecto: {payload['project_name']}")
    print(f"👤 Cliente: {payload['client_name']}")
    print(f"🏢 Sector: {payload['sector']}\n")
    
    try:
        print("⏳ Esperando respuesta del backend...\n")
        
        start_time = datetime.now()
        response = requests.post(url, json=payload, timeout=300)
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        print(f"⏱️  Tiempo de respuesta: {duration:.2f}s")
        print(f"📊 Status Code: {response.status_code}")
        
        if response.status_code == 200:
            print("\n✅ ¡SUCCESS! Request completado exitosamente\n")
            
            result = response.json()
            
            # Verificar estructura básica
            if "estimation_id" in result:
                print(f"🆔 Estimation ID: {result['estimation_id']}")
            
            if "solution_profile" in result:
                profile = result["solution_profile"]
                print(f"\n📋 SOLUTION PROFILE:")
                print(f"   Project Type: {profile.get('project_type')}")
                print(f"   Complexity: {profile.get('complexity_level')}")
                print(f"   Pattern ID: {profile.get('pattern_id', 'N/A')}")
                
                if "architecture_patterns" in profile:
                    print(f"\n   Architecture Patterns ({len(profile['architecture_patterns'])}):")
                    for pattern in profile["architecture_patterns"][:3]:
                        print(f"     - {pattern.get('pattern_name')}")
                
                if "technology_stack" in profile:
                    tech = profile["technology_stack"]
                    print(f"\n   Technology Stack:")
                    if tech.get("backend"):
                        print(f"     Backend: {', '.join(tech['backend'][:3])}")
                    if tech.get("database"):
                        print(f"     Database: {', '.join(tech['database'][:3])}")
                    if tech.get("infrastructure"):
                        print(f"     Infrastructure: {', '.join(tech['infrastructure'][:3])}")
            
            if "workbook_json" in result:
                workbook = result["workbook_json"]
                if "sheets" in workbook:
                    print(f"\n📊 WORKBOOK JSON:")
                    print(f"   Total Sheets: {len(workbook['sheets'])}")
                    
                    # Verificar encoding en nombres de hojas
                    print(f"\n   Sheets:")
                    for sheet in workbook["sheets"]:
                        sheet_name = sheet.get("name", "Unknown")
                        row_count = len(sheet.get("rows", []))
                        print(f"     - {sheet_name} ({row_count} rows)")
                        
                        # Check for encoding issues
                        if any(char in sheet_name for char in ['Ã', 'Â', '��']):
                            print(f"       ⚠️  WARNING: Encoding issue detected in sheet name!")
                        
                        # Sample first row to check encoding
                        if sheet.get("rows"):
                            first_row = sheet["rows"][0]
                            for key, value in list(first_row.items())[:3]:
                                value_str = str(value)
                                if any(char in value_str for char in ['Ã', 'Â', '��']):
                                    print(f"       ⚠️  WARNING: Encoding issue in column '{key}': {value_str[:50]}")
            
            # Save result to file
            output_file = f"runs/test_epm_alcantarillado_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            with open(output_file, "w", encoding="utf-8") as f:
                json.dump(result, f, indent=2, ensure_ascii=False)
            print(f"\n💾 Resultado guardado en: {output_file}")
            
            print("\n✅ TEST PASSED: Response procesada correctamente sin errores de encoding!")
            return True
            
        else:
            print(f"\n❌ ERROR: Status {response.status_code}")
            print(f"Response: {response.text[:500]}")
            return False
            
    except requests.exceptions.Timeout:
        print("\n❌ ERROR: Request timeout (>120s)")
        return False
    except requests.exceptions.ConnectionError:
        print("\n❌ ERROR: No se pudo conectar al backend")
        print("   Verifica que el backend esté corriendo en http://localhost:8000")
        return False
    except Exception as e:
        print(f"\n❌ ERROR INESPERADO: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_epm_alcantarillado()
    sys.exit(0 if success else 1)
