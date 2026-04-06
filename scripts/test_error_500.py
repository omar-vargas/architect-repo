"""Script para probar el error 500 con el JSON de EPM ML Alcantarillado."""
import requests
import json

# JSON del usuario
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

print("=" * 80)
print("TEST: POST /poc/estimate")
print("=" * 80)
print(f"\nPayload keys: {list(payload.keys())}")
print(f"Estimation ID: {payload['estimation_id']}")
print()

try:
    response = requests.post(
        "http://localhost:8000/poc/estimate",
        json=payload,
        timeout=120
    )
    
    print(f"Status Code: {response.status_code}")
    print()
    
    if response.status_code == 200:
        print("[OK] Request exitoso!")
        result = response.json()
        print(f"Estimation ID: {result.get('estimation_id')}")
        print(f"Project Type: {result.get('solution_profile', {}).get('project_type')}")
        print(f"Complexity: {result.get('solution_profile', {}).get('complexity_level')}")
    else:
        print(f"[ERROR] Status {response.status_code}")
        print("\nResponse:")
        try:
            error_detail = response.json()
            print(json.dumps(error_detail, indent=2, ensure_ascii=False))
        except:
            print(response.text)

except requests.exceptions.RequestException as e:
    print(f"[ERROR] Request failed: {e}")
