"""Script de prueba para el servicio de contexto histórico SQL.

Ejecutar:
    python scripts/test_historical_sql_context.py
"""

import asyncio
import json
import logging
import sys
from pathlib import Path

# Agregar src al path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config.settings import Settings
from src.infrastructure.sql_client import SQLClient, SQLSettings
from src.services.historical_sql_context_service import HistoricalSQLContextService

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


async def test_sql_connection() -> bool:
    """Prueba conexión SQL."""
    settings = Settings.load()
    
    if not settings.sql.enabled:
        logger.warning("SQL disabled (DB_ENABLED=false)")
        return False
    
    sql_settings = SQLSettings(
        server=settings.sql.server,
        name=settings.sql.name,
        user=settings.sql.user,
        password=settings.sql.password,
        driver=settings.sql.driver,
        port=settings.sql.port,
        timeout=settings.sql.timeout,
    )
    
    client = SQLClient(settings=sql_settings, logger=logger)
    
    try:
        result = await client.test_connection()
        if result:
            logger.info("[OK] SQL connection successful")
            return True
        else:
            logger.error("[FAIL] SQL connection test failed")
            return False
    except Exception as e:
        logger.error(f"[ERROR] SQL connection failed: {e}")
        return False


async def test_historical_context_service() -> None:
    """Prueba servicio de contexto histórico."""
    settings = Settings.load()
    
    if not settings.sql.enabled:
        logger.warning("SQL disabled, skipping test")
        return
    
    sql_settings = SQLSettings(
        server=settings.sql.server,
        name=settings.sql.name,
        user=settings.sql.user,
        password=settings.sql.password,
        driver=settings.sql.driver,
        port=settings.sql.port,
        timeout=settings.sql.timeout,
    )
    
    sql_client = SQLClient(settings=sql_settings, logger=logger)
    service = HistoricalSQLContextService(sql_client=sql_client, logger=logger)
    
    # Test 1: Buscar proyecto EPM
    logger.info("\n" + "="*80)
    logger.info("TEST 1: Buscar proyecto de EPM")
    logger.info("="*80)
    
    context1 = await service.get_context(
        client_name="Empresas Públicas de Medellín",
        project_name="Machine Learning",
        top_k=3,
        min_similarity_threshold=0.3
    )
    
    logger.info(f"Resultado: {context1.to_summary()}")
    
    if context1.found:
        logger.info("\n[OK] Contexto histórico encontrado:")
        for proj in context1.matched_projects[:3]:
            logger.info(f"  - {proj.client_name} / {proj.project_name} (score: {proj.similarity_score:.2f})")
        logger.info(f"\nComponentes: {len(context1.components)}")
        logger.info(f"Fases: {len(context1.effort_by_phase)}")
        logger.info(f"Roles: {len(context1.effort_by_role)}")
        logger.info(f"Team context: {len(context1.team_context)}")
        
        # Mostrar prompt context
        prompt_text = context1.to_prompt_context()
        logger.info(f"\n[PROMPT CONTEXT] ({len(prompt_text)} chars):\n")
        logger.info(prompt_text[:1000] + "..." if len(prompt_text) > 1000 else prompt_text)
        
        # Guardar resultado completo
        output_file = Path("outputs/historical_context_test.json")
        output_file.parent.mkdir(parents=True, exist_ok=True)
        output_file.write_text(
            json.dumps(context1.model_dump(), indent=2, ensure_ascii=False, default=str),
            encoding="utf-8"
        )
        logger.info(f"\n[OK] Resultado guardado en: {output_file}")
    else:
        logger.warning("[INFO] No se encontró contexto histórico")
    
    # Test 2: Cliente inexistente
    logger.info("\n" + "="*80)
    logger.info("TEST 2: Cliente inexistente")
    logger.info("="*80)
    
    context2 = await service.get_context(
        client_name="Cliente Ficticio XYZ123",
        project_name="Proyecto Inexistente ABC",
        top_k=3,
        min_similarity_threshold=0.5
    )
    
    logger.info(f"Resultado: {context2.to_summary()}")
    
    if not context2.found:
        logger.info("[OK] Como se esperaba, no se encontró contexto histórico")
    else:
        logger.warning("[WARN] Se encontró contexto histórico inesperadamente")


async def main() -> int:
    try:
        logger.info("="*80)
        logger.info("TEST: Servicio de contexto histórico SQL")
        logger.info("="*80 + "\n")
        
        # Test 1: Conexión SQL
        connection_ok = await test_sql_connection()
        
        if not connection_ok:
            logger.error("[FAIL] Conexión SQL fallida, no se pueden ejecutar más tests")
            return 1
        
        # Test 2: Servicio de contexto
        await test_historical_context_service()
        
        logger.info("\n" + "="*80)
        logger.info("[OK] Tests completados")
        logger.info("="*80)
        return 0
        
    except Exception as e:
        logger.exception(f"[ERROR] Test fallido: {e}")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
