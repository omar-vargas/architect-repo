"""Script para ejecutar estimación usando un archivo de texto como input.

Este script lee un archivo de texto (como PROMPT_PoC.txt) y lo usa como
contexto para el sistema de estimación presales con RAG.
"""

import argparse
import asyncio
import json
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.application.dto.estimation_request import EstimationRequest
from src.application.services.estimation_service import EstimationService
from src.config.container import get_container


def leer_archivo_contexto(archivo_path: str) -> str:
    """
    Lee el contenido de un archivo de texto.
    
    Args:
        archivo_path: Path al archivo
        
    Returns:
        Contenido del archivo como string
    """
    path = Path(archivo_path)
    
    if not path.exists():
        raise FileNotFoundError(f"Archivo no encontrado: {archivo_path}")
    
    with open(path, 'r', encoding='utf-8') as f:
        contenido = f.read()
    
    print(f"\n[OK] Archivo leido: {archivo_path}")
    print(f"[INFO] Longitud: {len(contenido)} caracteres")
    print(f"[INFO] Lineas: {len(contenido.splitlines())}")
    
    return contenido


def extraer_query_principal(contenido: str) -> str:
    """
    Extrae una query concisa del contenido del archivo.
    
    El ProjectContextAgent usará esta query para buscar en Azure Search.
    
    Args:
        contenido: Contenido completo del archivo
        
    Returns:
        Query optimizada para búsqueda
    """
    # Tomar las primeras líneas que suelen ser el resumen
    lineas = contenido.strip().split('\n')
    
    # Buscar la primera línea sustancial (más de 50 caracteres)
    for linea in lineas[:10]:  # Primeras 10 líneas
        linea = linea.strip()
        if len(linea) > 50 and not linea.startswith('#'):
            # Limitar a ~200 caracteres para la query
            query = linea[:200]
            print(f"\n[INFO] Query extraida: '{query}...'")
            return query
    
    # Fallback: usar todo el primer párrafo
    parrafo = ' '.join(lineas[:3])[:200]
    print(f"\n[INFO] Query extraida (fallback): '{parrafo}...'")
    return parrafo


async def ejecutar_estimacion_desde_archivo(
    archivo_path: str,
    estimation_id: str = None,
    output_path: str = None,
) -> dict:
    """
    Ejecuta el flujo completo de estimación usando un archivo como input.
    
    Flujo:
    1. Lee el archivo
    2. Extrae query principal
    3. ProjectContextAgent busca en Azure Search (RAG)
    4. Los demás agentes procesan y generan estimación
    
    Args:
        archivo_path: Path al archivo de entrada
        estimation_id: ID opcional para la estimación
        output_path: Path opcional para guardar resultados
        
    Returns:
        Resultados de la estimación
    """
    print("=" * 80)
    print("ESTIMACION PRESALES CON RAG - DESDE ARCHIVO")
    print("=" * 80)
    
    # 1. Leer archivo
    contenido = leer_archivo_contexto(archivo_path)
    
    # 2. Extraer query principal para RAG
    query = extraer_query_principal(contenido)
    
    # 3. Inicializar sistema
    print("\n[*] Inicializando sistema de estimacion...")
    container = get_container()
    service = EstimationService(container)
    
    # 4. Crear request
    # El ProjectContextAgent usará esta query para buscar en Azure Search
    request = EstimationRequest(
        project_query=query,
        estimation_id=estimation_id or f"EST-{Path(archivo_path).stem}",
    )
    
    print(f"\n[*] Iniciando estimacion con RAG...")
    print(f"[*] Estimation ID: {request.estimation_id}")
    print(f"[*] Query RAG: '{request.project_query}'")
    
    # 5. Ejecutar estimación (incluye RAG en ProjectContextAgent)
    response = await service.estimate(request)
    
    # 6. Mostrar resultados
    print("\n" + "=" * 80)
    print("RESULTADOS DE LA ESTIMACION")
    print("=" * 80)
    print(f"ID: {response.estimation_id}")
    print(f"Exito: {response.success}")
    print(f"Completado: {response.completion_percentage:.1f}%")
    print(f"Confianza: {response.overall_confidence:.2f}")
    
    if response.missing_sections:
        print(f"\nSecciones faltantes: {', '.join(response.missing_sections)}")
    
    # Métricas clave
    if response.excel_variables:
        vars = response.excel_variables
        print("\n--- METRICAS CLAVE ---")
        
        if "project_name" in vars:
            print(f"Proyecto: {vars['project_name']}")
        if "client_name" in vars:
            print(f"Cliente: {vars['client_name']}")
        if "total_effort_hours" in vars:
            print(f"Esfuerzo Total: {vars['total_effort_hours']:.0f} horas")
        if "total_with_contingency" in vars:
            print(f"Con Contingencia: {vars['total_with_contingency']:.0f} horas")
        if "project_duration_weeks" in vars:
            print(f"Duracion: {vars['project_duration_weeks']} semanas")
        if "peak_team_size" in vars:
            print(f"Tamano Equipo: {vars['peak_team_size']} personas")
        if "estimated_monthly_azure_cost" in vars:
            print(f"Costo Azure: ${vars['estimated_monthly_azure_cost']:.2f}/mes")
        if "overall_risk_level" in vars:
            print(f"Nivel Riesgo: {vars['overall_risk_level']}")
    
    # 7. Guardar resultados si se especificó output
    if output_path:
        output_data = {
            "input_file": str(archivo_path),
            "input_content": contenido,
            "query_used": query,
            "request": request.model_dump(),
            "response": response.model_dump(),
        }
        
        output_file = Path(output_path)
        output_file.write_text(json.dumps(output_data, indent=2, default=str), encoding='utf-8')
        print(f"\n[OK] Resultados guardados en: {output_path}")
    
    print("=" * 80)
    
    return response.model_dump()


def setup_argparse() -> argparse.ArgumentParser:
    """Setup argument parser."""
    parser = argparse.ArgumentParser(
        description="Ejecutar estimacion usando archivo de texto como input",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos:
  # Ejecutar con archivo de texto
  python scripts/estimar_desde_archivo.py --input PROMPT_PoC.txt
  
  # Con ID personalizado
  python scripts/estimar_desde_archivo.py --input PROMPT_PoC.txt --id EST-2024-ML-001
  
  # Guardar resultados
  python scripts/estimar_desde_archivo.py --input PROMPT_PoC.txt --output resultados.json
        """
    )
    
    parser.add_argument(
        "--input",
        "-i",
        required=True,
        help="Archivo de texto con la descripcion del proyecto"
    )
    
    parser.add_argument(
        "--id",
        dest="estimation_id",
        help="ID opcional para la estimacion"
    )
    
    parser.add_argument(
        "--output",
        "-o",
        help="Archivo para guardar resultados JSON"
    )
    
    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default="INFO",
        help="Nivel de logging"
    )
    
    return parser


async def main() -> int:
    """Main entry point."""
    parser = setup_argparse()
    args = parser.parse_args()
    
    import logging
    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    
    try:
        await ejecutar_estimacion_desde_archivo(
            archivo_path=args.input,
            estimation_id=args.estimation_id,
            output_path=args.output,
        )
        return 0
    
    except FileNotFoundError as e:
        print(f"\n[ERROR] {e}")
        return 1
    
    except Exception as e:
        print(f"\n[ERROR] Error inesperado: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
