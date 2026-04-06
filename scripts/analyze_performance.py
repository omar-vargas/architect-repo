"""Script para analizar tiempos de ejecución del pipeline de estimación.

Ejecutar:
    python scripts/analyze_performance.py
"""

import asyncio
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import requests

# Payload de prueba
PAYLOAD = {
    "estimation_id": "PERF-TEST-2026",
    "project_name": "Sistema de Machine Learning",
    "client_name": "Cliente Test",
    "sector": "tecnologia",
    "business_drivers": ["Optimizar procesos", "Reducir costos"],
    "technical_drivers": ["Automatizar pipelines", "Integrar con sistemas"],
    "constraints": ["Cumplir estándares", "Documentación obligatoria"],
    "requirements_summary": "Se requiere implementar un sistema de ML en producción.",
    "existing_systems": ["Data Lake"],
    "expected_scale": "Procesamiento diario"
}

BACKEND_URL = "http://localhost:8000"


def test_estimation_performance():
    """Ejecuta estimación y mide tiempos."""
    print("="*80)
    print("ANÁLISIS DE PERFORMANCE - Pipeline de Estimación")
    print("="*80)
    print()
    
    print("[INFO] Ejecutando estimación...")
    print(f"[INFO] Backend: {BACKEND_URL}")
    print()
    
    start_time = time.time()
    
    try:
        response = requests.post(
            f"{BACKEND_URL}/poc/estimate",
            json=PAYLOAD,
            headers={"Content-Type": "application/json"},
            timeout=600  # 10 minutos max
        )
        
        end_time = time.time()
        total_time = end_time - start_time
        
        if response.status_code == 200:
            print("[OK] Estimación completada")
            print(f"[OK] Tiempo total: {total_time:.2f} segundos ({total_time/60:.2f} minutos)")
            print()
            
            data = response.json()
            
            # Analizar audit trail si existe
            if "audit_trail" in data:
                audit = data["audit_trail"]
                if "executions" in audit:
                    print("="*80)
                    print("TIEMPOS POR AGENTE")
                    print("="*80)
                    print()
                    
                    executions = audit["executions"]
                    agent_times = {}
                    
                    for execution in executions:
                        agent_name = execution.get("agent_name", "unknown")
                        started_at = execution.get("started_at")
                        completed_at = execution.get("completed_at")
                        
                        if started_at and completed_at:
                            # Calcular duración
                            from datetime import datetime
                            try:
                                start = datetime.fromisoformat(started_at.replace("Z", "+00:00"))
                                end = datetime.fromisoformat(completed_at.replace("Z", "+00:00"))
                                duration = (end - start).total_seconds()
                                agent_times[agent_name] = duration
                            except:
                                pass
                    
                    # Ordenar por tiempo
                    sorted_agents = sorted(agent_times.items(), key=lambda x: x[1], reverse=True)
                    
                    for agent_name, duration in sorted_agents:
                        percentage = (duration / total_time) * 100
                        print(f"  {agent_name:40s} : {duration:6.2f}s  ({percentage:5.1f}%)")
                    
                    print()
                    print("="*80)
                    print("ANÁLISIS")
                    print("="*80)
                    print()
                    
                    # Identificar cuellos de botella
                    if sorted_agents:
                        slowest_agent, slowest_time = sorted_agents[0]
                        print(f"[INFO] Agente más lento: {slowest_agent} ({slowest_time:.2f}s)")
                        
                        if slowest_time > 30:
                            print(f"[WARN] {slowest_agent} está tomando más de 30 segundos")
                            print(f"[TIP]  Revisar optimizaciones para este agente")
                        
                        print()
                    
                    # Calcular tiempo en LLM vs otros
                    llm_agents = ["solution_classification", "functional_scope", "parametric_estimation", 
                                  "cloud_architecture", "staffing", "risk_analysis"]
                    
                    llm_time = sum(agent_times.get(agent, 0) for agent in llm_agents)
                    other_time = total_time - llm_time
                    
                    print(f"[INFO] Tiempo en agentes LLM: {llm_time:.2f}s ({(llm_time/total_time)*100:.1f}%)")
                    print(f"[INFO] Tiempo en otros procesos: {other_time:.2f}s ({(other_time/total_time)*100:.1f}%)")
                    print()
            
            # Analizar tamaño de respuesta
            response_size = len(json.dumps(data))
            print(f"[INFO] Tamaño de respuesta: {response_size/1024:.2f} KB")
            
            # Contar chunks RAG
            if "project_context" in data:
                ctx = data["project_context"]
                if "raw_search_results" in ctx:
                    chunk_count = len(ctx["raw_search_results"])
                    print(f"[INFO] Chunks RAG recuperados: {chunk_count}")
            
            # Contar hojas Excel
            if "workbook_json" in data:
                wb = data["workbook_json"]
                if "sheets" in wb:
                    sheet_count = len(wb["sheets"])
                    print(f"[INFO] Hojas Excel generadas: {sheet_count}")
            
            print()
            print("="*80)
            print("RECOMENDACIONES")
            print("="*80)
            print()
            
            if total_time > 90:
                print("[OPTIMIZACIÓN] El pipeline tarda más de 90 segundos")
                print()
                print("Opciones para optimizar:")
                print()
                print("1. SIN SACRIFICAR CALIDAD:")
                print("   - Reducir top_k de búsquedas RAG (de 50 a 30)")
                print("   - Caché de embeddings frecuentes")
                print("   - Paralelizar búsquedas independientes")
                print()
                print("2. CON TRADE-OFFS MENORES:")
                print("   - Reducir max_tokens del LLM (de 8000 a 4000)")
                print("   - Simplificar prompts (más concisos)")
                print("   - Reducir número de chunks curados (de 12 a 8)")
                print()
                print("3. CON TRADE-OFFS MAYORES:")
                print("   - Deshabilitar Fase C (recomendación dual)")
                print("   - Reducir hojas de Excel (de 7 a 5)")
                print("   - Usar modelo más rápido (gpt-4o-mini)")
                print()
            else:
                print("[OK] Tiempo de ejecución aceptable (<90s)")
            
            return 0
        
        else:
            print(f"[ERROR] Status: {response.status_code}")
            print(f"[ERROR] Response: {response.text[:500]}")
            return 1
    
    except requests.exceptions.Timeout:
        print("[ERROR] Timeout después de 10 minutos")
        print("[WARN] El pipeline es demasiado lento")
        return 1
    
    except Exception as e:
        print(f"[ERROR] {e}")
        return 1


if __name__ == "__main__":
    exit_code = test_estimation_performance()
    sys.exit(exit_code)
