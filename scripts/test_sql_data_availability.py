"""
Script para verificar la disponibilidad de datos en la base SQL.

Este script verifica:
1. Conexión a la base de datos
2. Cantidad de registros en la tabla Project
3. Muestra de datos (ClientName, ProjectName, Process)
4. Búsqueda simulada con el input del usuario

Uso:
    python scripts/test_sql_data_availability.py
"""

import asyncio
import logging
import sys
from pathlib import Path

# Agregar src al path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config.settings import Settings
from src.infrastructure.sql_client import SQLClient

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


async def main():
    """Verificar datos disponibles en SQL."""
    logger.info("=" * 80)
    logger.info("VERIFICACIÓN DE DATOS EN SQL")
    logger.info("=" * 80)
    
    # Cargar settings
    settings = Settings()
    
    # Verificar que SQL esté habilitado
    if not settings.sql.enabled:
        logger.error("❌ SQL está DESHABILITADO en settings")
        logger.error("Verifica que DB_ENABLED=true en el archivo .env")
        return
    
    logger.info("✅ SQL está HABILITADO")
    logger.info(f"  - Server: {settings.sql.server}")
    logger.info(f"  - Database: {settings.sql.name}")
    logger.info(f"  - User: {settings.sql.user}")
    logger.info("")
    
    # Crear cliente SQL
    sql_client = SQLClient(settings=settings.sql)
    
    try:
        # Test 1: Contar registros en la tabla Project
        logger.info("📊 TEST 1: Contando registros en la tabla Project...")
        query_count = "SELECT COUNT(*) as total FROM dbo.Project"
        result_count = await sql_client.execute_query(query_count)
        total_projects = result_count[0]["total"] if result_count else 0
        logger.info(f"  ✅ Total de proyectos en la tabla: {total_projects}")
        
        if total_projects == 0:
            logger.warning("  ⚠️ La tabla 'Project' está VACÍA. No hay datos para buscar.")
            logger.warning("  Solución: Poblar la tabla con datos de proyectos históricos")
            return
        
        logger.info("")
        
        # Test 2: Mostrar primeros 10 proyectos
        logger.info("📋 TEST 2: Primeros 10 proyectos en la tabla...")
        query_sample = """
        SELECT TOP 10
            ProjectId,
            ClientName,
            ProjectName,
            Process,
            CloudTarget,
            ComplexityOverall
        FROM dbo.Project
        ORDER BY ProjectId
        """
        result_sample = await sql_client.execute_query(query_sample)
        
        if result_sample:
            logger.info(f"  ✅ Se encontraron {len(result_sample)} proyectos de muestra:")
            for i, proj in enumerate(result_sample, 1):
                logger.info(f"    [{i}] ID={proj['ProjectId']}, "
                           f"Cliente='{proj['ClientName']}', "
                           f"Proyecto='{proj['ProjectName']}', "
                           f"Process='{proj['Process']}'")
        else:
            logger.warning("  ⚠️ No se pudieron leer proyectos de muestra")
        
        logger.info("")
        
        # Test 3: Buscar con el input del usuario
        logger.info("🔍 TEST 3: Buscar proyectos similares al input del usuario...")
        test_client = "Cliente Ejemplo"
        test_project = "Despliegue productivo de modelo ML para predicción de fallas"
        
        logger.info(f"  Input búsqueda:")
        logger.info(f"    - Cliente: '{test_client}'")
        logger.info(f"    - Proyecto: '{test_project}'")
        logger.info("")
        
        # Test 3a: Exact match
        logger.info("  📌 Estrategia 1: EXACT MATCH")
        query_exact = """
        SELECT 
            ProjectId,
            ClientName,
            ProjectName,
            Process
        FROM dbo.Project
        WHERE LOWER(ClientName) = LOWER(?)
        OR LOWER(ProjectName) = LOWER(?)
        OR LOWER(Process) = LOWER(?)
        """
        result_exact = await sql_client.execute_query(
            query_exact, 
            params=(test_client, test_project, test_project)
        )
        
        if result_exact:
            logger.info(f"    ✅ EXACT MATCH encontró {len(result_exact)} proyecto(s):")
            for proj in result_exact:
                logger.info(f"      - {proj['ClientName']} / {proj['ProjectName']}")
        else:
            logger.info("    ❌ EXACT MATCH no encontró proyectos")
        
        logger.info("")
        
        # Test 3b: LIKE match
        logger.info("  📌 Estrategia 2: LIKE MATCH (contiene)")
        query_like = """
        SELECT 
            ProjectId,
            ClientName,
            ProjectName,
            Process
        FROM dbo.Project
        WHERE (
            ClientName LIKE '%' + ? + '%'
            OR ? LIKE '%' + ClientName + '%'
        )
        OR (
            ProjectName LIKE '%' + ? + '%'
            OR ? LIKE '%' + ProjectName + '%'
        )
        OR (
            Process LIKE '%' + ? + '%'
            OR ? LIKE '%' + Process + '%'
        )
        """
        result_like = await sql_client.execute_query(
            query_like,
            params=(
                test_client, test_client,
                test_project, test_project,
                test_project, test_project
            )
        )
        
        if result_like:
            logger.info(f"    ✅ LIKE MATCH encontró {len(result_like)} proyecto(s):")
            for proj in result_like[:5]:  # Mostrar solo los primeros 5
                logger.info(f"      - {proj['ClientName']} / {proj['ProjectName']}")
        else:
            logger.info("    ❌ LIKE MATCH no encontró proyectos")
        
        logger.info("")
        
        # Test 3c: Fuzzy match (simulado con palabras clave)
        logger.info("  📌 Estrategia 3: FUZZY MATCH (keywords)")
        keywords = ["ml", "modelo", "prediccion", "fallas"]
        logger.info(f"    Keywords: {keywords}")
        
        query_fuzzy = """
        SELECT 
            ProjectId,
            ClientName,
            ProjectName,
            Process
        FROM dbo.Project
        WHERE LOWER(ProjectName) LIKE '%ml%'
        OR LOWER(ProjectName) LIKE '%modelo%'
        OR LOWER(ProjectName) LIKE '%prediccion%'
        OR LOWER(Process) LIKE '%ml%'
        OR LOWER(Process) LIKE '%modelo%'
        """
        result_fuzzy = await sql_client.execute_query(query_fuzzy)
        
        if result_fuzzy:
            logger.info(f"    ✅ FUZZY MATCH encontró {len(result_fuzzy)} proyecto(s):")
            for proj in result_fuzzy[:5]:
                logger.info(f"      - {proj['ClientName']} / {proj['ProjectName']}")
        else:
            logger.info("    ❌ FUZZY MATCH no encontró proyectos")
        
        logger.info("")
        
        # Resumen
        logger.info("=" * 80)
        logger.info("RESUMEN")
        logger.info("=" * 80)
        logger.info(f"✅ Total proyectos en DB: {total_projects}")
        logger.info(f"  - EXACT MATCH: {len(result_exact) if result_exact else 0} proyectos")
        logger.info(f"  - LIKE MATCH: {len(result_like) if result_like else 0} proyectos")
        logger.info(f"  - FUZZY MATCH: {len(result_fuzzy) if result_fuzzy else 0} proyectos")
        
        if not result_exact and not result_like and not result_fuzzy:
            logger.warning("")
            logger.warning("⚠️ NINGUNA ESTRATEGIA encontró proyectos similares")
            logger.warning("Razones posibles:")
            logger.warning("  1. Los nombres de proyectos en la DB son muy diferentes al input")
            logger.warning("  2. La columna 'Process' no contiene información relevante")
            logger.warning("  3. Necesitas ajustar el threshold de similitud (actualmente 0.3)")
            logger.warning("  4. Considera agregar más datos de proyectos históricos a la DB")
        
    except Exception as e:
        logger.error(f"❌ Error al ejecutar queries: {e}", exc_info=True)


if __name__ == "__main__":
    asyncio.run(main())
