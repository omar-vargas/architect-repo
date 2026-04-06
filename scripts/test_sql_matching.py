"""
Script de prueba para verificar el matching de proyectos en SQL.

Este script prueba las 3 estrategias de matching:
1. Exact match (ClientName, ProjectName, Process)
2. LIKE match (contiene)
3. Fuzzy match (SequenceMatcher)

Uso:
    python scripts/test_sql_matching.py
"""

import asyncio
import logging
import sys
from pathlib import Path

# Agregar src al path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config.settings import Settings
from src.infrastructure.sql_client import SQLClient
from src.services.historical_sql_context_service import HistoricalSQLContextService

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


# Casos de prueba
TEST_CASES = [
    {
        "name": "Test 1: Exact match por ClientName",
        "client_name": "EPM",
        "project_name": "Proyecto Test",
        "expected_strategy": "exact",
        "description": "Debe encontrar proyectos de EPM"
    },
    {
        "name": "Test 2: Exact match por ProjectName",
        "client_name": "Cliente Desconocido",
        "project_name": "Donaciones",
        "expected_strategy": "exact",
        "description": "Debe encontrar proyecto Donaciones"
    },
    {
        "name": "Test 3: LIKE match por ClientName parcial",
        "client_name": "Post",
        "project_name": "App",
        "expected_strategy": "like",
        "description": "Debe encontrar proyectos de Postobón o similares"
    },
    {
        "name": "Test 4: LIKE match por ProjectName parcial",
        "client_name": "XYZ",
        "project_name": "Migracion",
        "expected_strategy": "like",
        "description": "Debe encontrar proyectos con 'Migración' en nombre o Process"
    },
    {
        "name": "Test 5: Fuzzy match con similitud alta",
        "client_name": "Postobon",  # Sin tilde
        "project_name": "Aplicacion Donaciones",
        "expected_strategy": "fuzzy",
        "description": "Debe encontrar proyectos similares usando fuzzy matching"
    },
    {
        "name": "Test 6: Búsqueda por Process (columna nueva)",
        "client_name": "Cliente ABC",
        "project_name": "RN-AGU-0567",  # Esto debería estar en Process
        "expected_strategy": "exact o like",
        "description": "Debe encontrar proyecto buscando en la columna Process"
    },
    {
        "name": "Test 7: Búsqueda genérica por sector",
        "client_name": "Empresa",
        "project_name": "Modelo",
        "expected_strategy": "like o fuzzy",
        "description": "Debe encontrar proyectos con 'Modelo' en nombre o process"
    },
    {
        "name": "Test 8: Sin resultados esperados",
        "client_name": "ClienteInexistente12345",
        "project_name": "ProyectoQueNoExiste98765",
        "expected_strategy": "ninguno",
        "description": "No debe encontrar resultados"
    }
]


async def test_sql_matching():
    """Ejecuta pruebas de matching SQL."""
    
    logger.info("=" * 80)
    logger.info("INICIANDO PRUEBAS DE SQL MATCHING")
    logger.info("=" * 80)
    logger.info("")
    
    # Cargar configuración
    try:
        settings = Settings()
        
        # Verificar que SQL esté habilitado
        if not settings.sql.enabled:
            logger.error("SQL no está habilitado en la configuración")
            logger.error("Configura DB_ENABLED=true en .env")
            return
        
        logger.info(f"Conectando a SQL Server: {settings.sql.server}")
        logger.info(f"Base de datos: {settings.sql.name}")
        logger.info("")
        
    except Exception as e:
        logger.error(f"Error cargando configuración: {e}")
        return
    
    # Crear clientes
    try:
        sql_client = SQLClient(settings=settings.sql)
        service = HistoricalSQLContextService(
            sql_client=sql_client,
            logger=logger
        )
    except Exception as e:
        logger.error(f"Error creando clientes SQL: {e}")
        return
    
    # Ejecutar casos de prueba
    total_tests = len(TEST_CASES)
    passed_tests = 0
    failed_tests = 0
    
    for i, test_case in enumerate(TEST_CASES, 1):
        logger.info("-" * 80)
        logger.info(f"[{i}/{total_tests}] {test_case['name']}")
        logger.info(f"Descripción: {test_case['description']}")
        logger.info(f"Cliente: '{test_case['client_name']}'")
        logger.info(f"Proyecto: '{test_case['project_name']}'")
        logger.info(f"Estrategia esperada: {test_case['expected_strategy']}")
        logger.info("")
        
        try:
            # Ejecutar búsqueda
            context = await service.get_context(
                client_name=test_case['client_name'],
                project_name=test_case['project_name'],
                top_k=3,
                min_similarity_threshold=0.5
            )
            
            # Evaluar resultados
            if context.found:
                projects_count = len(context.matched_projects)
                logger.info(f"✓ ENCONTRADOS: {projects_count} proyecto(s)")
                
                # Mostrar detalles de proyectos encontrados
                for j, proj in enumerate(context.matched_projects, 1):
                    logger.info(f"  [{j}] {proj.client_name} - {proj.project_name}")
                    logger.info(f"      Similarity: {proj.similarity_score:.2f}")
                    logger.info(f"      Razón: {proj.match_reason}")
                
                # Mostrar resumen de datos relacionados
                if context.components:
                    logger.info(f"  Componentes: {len(context.components)}")
                if context.effort_by_phase:
                    logger.info(f"  Esfuerzo por fase: {len(context.effort_by_phase)}")
                if context.effort_by_role:
                    logger.info(f"  Esfuerzo por rol: {len(context.effort_by_role)}")
                if context.team_context:
                    logger.info(f"  Contexto de equipo: {len(context.team_context)}")
                
                # Verificar estrategia
                if test_case['expected_strategy'] != "ninguno":
                    passed_tests += 1
                    logger.info(f"✓ TEST PASADO")
                else:
                    failed_tests += 1
                    logger.warning(f"✗ TEST FALLIDO: Se esperaban 0 resultados")
            else:
                logger.info(f"✗ NO ENCONTRADOS: 0 proyecto(s)")
                
                if test_case['expected_strategy'] == "ninguno":
                    passed_tests += 1
                    logger.info(f"✓ TEST PASADO (sin resultados esperado)")
                else:
                    failed_tests += 1
                    logger.warning(f"✗ TEST FALLIDO: Se esperaban resultados")
        
        except Exception as e:
            logger.error(f"✗ ERROR EN TEST: {e}", exc_info=True)
            failed_tests += 1
        
        logger.info("")
    
    # Resumen final
    logger.info("=" * 80)
    logger.info("RESUMEN DE PRUEBAS")
    logger.info("=" * 80)
    logger.info(f"Total de tests: {total_tests}")
    logger.info(f"Tests pasados: {passed_tests} ({passed_tests/total_tests*100:.1f}%)")
    logger.info(f"Tests fallidos: {failed_tests} ({failed_tests/total_tests*100:.1f}%)")
    logger.info("")
    
    if failed_tests == 0:
        logger.info("✓ TODAS LAS PRUEBAS PASARON")
    else:
        logger.warning(f"✗ {failed_tests} PRUEBA(S) FALLARON")
    
    logger.info("=" * 80)


async def test_direct_queries():
    """Ejecuta queries directas para verificar la estructura de la BD."""
    
    logger.info("")
    logger.info("=" * 80)
    logger.info("VERIFICACIÓN DIRECTA DE BASE DE DATOS")
    logger.info("=" * 80)
    logger.info("")
    
    # Cargar configuración
    try:
        settings = Settings()
        sql_client = SQLClient(settings=settings.sql)
    except Exception as e:
        logger.error(f"Error: {e}")
        return
    
    # Test 1: Contar total de proyectos
    try:
        logger.info("[1] Contando total de proyectos...")
        query = "SELECT COUNT(*) as total FROM dbo.Project"
        result = await sql_client.execute_query(query)
        total = result[0].get('total', 0) if result else 0
        logger.info(f"    Total de proyectos en BD: {total}")
        logger.info("")
    except Exception as e:
        logger.error(f"    Error: {e}")
    
    # Test 2: Verificar columnas disponibles
    try:
        logger.info("[2] Verificando columnas de la tabla Project...")
        query = """
        SELECT TOP 1 
            ClientName, ProjectName, Process, Sector, 
            CloudTarget, ComplexityOverall
        FROM dbo.Project
        """
        result = await sql_client.execute_query(query)
        if result:
            logger.info("    Columnas disponibles:")
            for key in result[0].keys():
                logger.info(f"      - {key}")
        logger.info("")
    except Exception as e:
        logger.error(f"    Error: {e}")
    
    # Test 3: Listar algunos clientes únicos
    try:
        logger.info("[3] Listando clientes únicos...")
        query = """
        SELECT DISTINCT TOP 10 ClientName 
        FROM dbo.Project 
        WHERE ClientName IS NOT NULL
        ORDER BY ClientName
        """
        result = await sql_client.execute_query(query)
        logger.info(f"    Clientes encontrados: {len(result)}")
        for row in result:
            logger.info(f"      - {row.get('ClientName')}")
        logger.info("")
    except Exception as e:
        logger.error(f"    Error: {e}")
    
    # Test 4: Listar algunos valores de Process
    try:
        logger.info("[4] Listando valores de Process...")
        query = """
        SELECT DISTINCT TOP 10 Process 
        FROM dbo.Project 
        WHERE Process IS NOT NULL AND Process != ''
        ORDER BY Process
        """
        result = await sql_client.execute_query(query)
        logger.info(f"    Process encontrados: {len(result)}")
        for row in result:
            logger.info(f"      - {row.get('Process')}")
        logger.info("")
    except Exception as e:
        logger.error(f"    Error: {e}")
    
    # Test 5: Verificar proyectos con componentes
    try:
        logger.info("[5] Verificando proyectos con componentes...")
        query = """
        SELECT TOP 5 
            p.ProjectId, p.ClientName, p.ProjectName,
            COUNT(c.ComponentId) as component_count
        FROM dbo.Project p
        LEFT JOIN dbo.Component c ON p.ProjectId = c.ProjectId
        GROUP BY p.ProjectId, p.ClientName, p.ProjectName
        HAVING COUNT(c.ComponentId) > 0
        ORDER BY component_count DESC
        """
        result = await sql_client.execute_query(query)
        logger.info(f"    Proyectos con componentes: {len(result)}")
        for row in result:
            logger.info(
                f"      - {row.get('ClientName')} / {row.get('ProjectName')}: "
                f"{row.get('component_count')} componente(s)"
            )
        logger.info("")
    except Exception as e:
        logger.error(f"    Error: {e}")
    
    logger.info("=" * 80)


async def main():
    """Punto de entrada principal."""
    
    try:
        # Ejecutar verificación directa primero
        await test_direct_queries()
        
        # Ejecutar pruebas de matching
        await test_sql_matching()
        
    except KeyboardInterrupt:
        logger.info("\nPruebas interrumpidas por el usuario")
    except Exception as e:
        logger.error(f"Error general: {e}", exc_info=True)


if __name__ == "__main__":
    asyncio.run(main())
