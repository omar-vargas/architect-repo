"""Script para configurar optimizaciones de performance.

Uso:
    # Ver configuración actual
    python scripts\configure_performance.py --show

    # Aplicar nivel 1 (sin sacrificar calidad)
    python scripts\configure_performance.py --level 1

    # Aplicar nivel 2 (trade-offs menores)
    python scripts\configure_performance.py --level 2

    # Modo rápido personalizado
    python scripts\configure_performance.py --custom --max-tokens 4000 --top-k 8 --disable-sql
"""

import argparse
import os
import sys
from pathlib import Path

# Agregar raíz del proyecto al path
sys.path.insert(0, str(Path(__file__).parent.parent))


def read_env_file() -> dict:
    """Lee el archivo .env actual."""
    env_file = Path(".env")
    if not env_file.exists():
        print("[ERROR] Archivo .env no encontrado")
        return {}
    
    env_vars = {}
    with open(env_file, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                env_vars[key.strip()] = value.strip()
    
    return env_vars


def write_env_file(env_vars: dict):
    """Escribe el archivo .env con las variables actualizadas."""
    env_file = Path(".env")
    
    # Crear backup
    backup_file = Path(".env.backup")
    if env_file.exists():
        import shutil
        shutil.copy(env_file, backup_file)
        print(f"[INFO] Backup creado: {backup_file}")
    
    # Escribir nuevo .env
    with open(env_file, "w", encoding="utf-8") as f:
        f.write("# ============================================\n")
        f.write("# Archivo .env - Configuracion del Sistema\n")
        f.write("# ============================================\n\n")
        
        for key, value in sorted(env_vars.items()):
            f.write(f"{key}={value}\n")
    
    print(f"[OK] Archivo .env actualizado")


def show_current_config():
    """Muestra la configuración actual."""
    env_vars = read_env_file()
    
    print("="*80)
    print("CONFIGURACION ACTUAL DE PERFORMANCE")
    print("="*80)
    print()
    
    # Variables clave de performance
    perf_vars = {
        "OPTIMIZATION_LEVEL": env_vars.get("OPTIMIZATION_LEVEL", "No configurado"),
        "AZURE_OPENAI_MAX_TOKENS": env_vars.get("AZURE_OPENAI_MAX_TOKENS", "No configurado"),
        "AZURE_OPENAI_TEMPERATURE": env_vars.get("AZURE_OPENAI_TEMPERATURE", "No configurado"),
        "DB_ENABLED": env_vars.get("DB_ENABLED", "No configurado"),
        "RAG_TOP_K": env_vars.get("RAG_TOP_K", "No configurado"),
        "RAG_CANDIDATE_POOL": env_vars.get("RAG_CANDIDATE_POOL", "No configurado"),
    }
    
    for key, value in perf_vars.items():
        print(f"  {key:30s} : {value}")
    
    print()
    
    # Interpretar nivel
    level = env_vars.get("OPTIMIZATION_LEVEL", "0")
    if level == "1":
        print("[INFO] Nivel 1: Optimizacion sin sacrificar calidad")
    elif level == "2":
        print("[INFO] Nivel 2: Trade-offs menores")
    elif level == "3":
        print("[INFO] Nivel 3: Modo ultra-rapido")
    else:
        print("[INFO] Sin nivel de optimizacion configurado")
    
    print()


def apply_level_1():
    """Aplica optimizaciones de Nivel 1 (sin sacrificar calidad)."""
    print("="*80)
    print("APLICANDO NIVEL 1: Optimizacion sin sacrificar calidad")
    print("="*80)
    print()
    
    env_vars = read_env_file()
    
    # Actualizar variables
    env_vars["OPTIMIZATION_LEVEL"] = "1"
    env_vars["RAG_TOP_K"] = "10"  # Reducir de 12 a 10
    env_vars["RAG_CANDIDATE_POOL"] = "30"  # Reducir de 40 a 30
    env_vars["AZURE_OPENAI_TEMPERATURE"] = "0.4"  # Reducir de 0.7 a 0.4
    env_vars["AZURE_OPENAI_MAX_TOKENS"] = "5000"  # Reducir de 8000 a 5000
    env_vars["ENABLE_PARALLEL_SEARCH"] = "true"  # Paralelizar búsquedas
    env_vars["ENABLE_EMBEDDING_CACHE"] = "true"  # Caché de embeddings
    
    write_env_file(env_vars)
    
    print("[OK] Cambios aplicados:")
    print("  - RAG top_k: 12 -> 10")
    print("  - RAG candidate pool: 40 -> 30")
    print("  - LLM temperature: 0.7 -> 0.4")
    print("  - LLM max_tokens: 8000 -> 5000")
    print("  - Busquedas paralelas: Activado")
    print("  - Cache embeddings: Activado")
    print()
    print("Reduccion esperada: 20-30% (sin sacrificar calidad)")
    print()


def apply_level_2():
    """Aplica optimizaciones de Nivel 2 (trade-offs menores)."""
    print("="*80)
    print("APLICANDO NIVEL 2: Trade-offs menores")
    print("="*80)
    print()
    
    env_vars = read_env_file()
    
    # Aplicar Nivel 1 primero
    env_vars["OPTIMIZATION_LEVEL"] = "2"
    env_vars["RAG_TOP_K"] = "8"  # Reducir más
    env_vars["RAG_CANDIDATE_POOL"] = "25"
    env_vars["AZURE_OPENAI_TEMPERATURE"] = "0.3"
    env_vars["AZURE_OPENAI_MAX_TOKENS"] = "4000"  # Reducir más
    env_vars["ENABLE_PARALLEL_SEARCH"] = "true"
    env_vars["ENABLE_EMBEDDING_CACHE"] = "true"
    env_vars["DB_ENABLED"] = "false"  # Deshabilitar SQL context
    env_vars["WORKBOOK_SIMPLIFIED"] = "true"  # Simplificar Excel
    
    write_env_file(env_vars)
    
    print("[OK] Cambios aplicados:")
    print("  - RAG top_k: 12 -> 8")
    print("  - RAG candidate pool: 40 -> 25")
    print("  - LLM temperature: 0.7 -> 0.3")
    print("  - LLM max_tokens: 8000 -> 4000")
    print("  - SQL Context: Deshabilitado")
    print("  - Workbook Excel: Simplificado (5 hojas)")
    print()
    print("Reduccion esperada: 40-50% (trade-offs menores)")
    print()


def apply_level_3():
    """Aplica optimizaciones de Nivel 3 (modo ultra-rápido)."""
    print("="*80)
    print("APLICANDO NIVEL 3: Modo ultra-rapido")
    print("="*80)
    print()
    print("[WARN] Este modo sacrifica funcionalidad significativa")
    print("[WARN] Solo recomendado para testing o demos rapidos")
    print()
    
    env_vars = read_env_file()
    
    env_vars["OPTIMIZATION_LEVEL"] = "3"
    env_vars["RAG_TOP_K"] = "5"  # Muy reducido
    env_vars["RAG_CANDIDATE_POOL"] = "15"
    env_vars["AZURE_OPENAI_TEMPERATURE"] = "0.2"
    env_vars["AZURE_OPENAI_MAX_TOKENS"] = "3000"
    env_vars["ENABLE_PARALLEL_SEARCH"] = "true"
    env_vars["ENABLE_EMBEDDING_CACHE"] = "true"
    env_vars["DB_ENABLED"] = "false"
    env_vars["WORKBOOK_SIMPLIFIED"] = "true"
    env_vars["ENABLE_PHASE_C"] = "false"  # Deshabilitar Fase C
    env_vars["WORKBOOK_MINIMAL"] = "true"  # Solo 3 hojas
    
    write_env_file(env_vars)
    
    print("[OK] Cambios aplicados:")
    print("  - RAG top_k: 12 -> 5")
    print("  - RAG candidate pool: 40 -> 15")
    print("  - LLM temperature: 0.7 -> 0.2")
    print("  - LLM max_tokens: 8000 -> 3000")
    print("  - SQL Context: Deshabilitado")
    print("  - Fase C (Recomendacion Dual): Deshabilitada")
    print("  - Workbook Excel: Minimo (3 hojas)")
    print()
    print("Reduccion esperada: 60-70% (trade-offs MAYORES)")
    print()


def apply_custom(args):
    """Aplica configuración personalizada."""
    print("="*80)
    print("APLICANDO CONFIGURACION PERSONALIZADA")
    print("="*80)
    print()
    
    env_vars = read_env_file()
    
    if args.max_tokens:
        env_vars["AZURE_OPENAI_MAX_TOKENS"] = str(args.max_tokens)
        print(f"  - max_tokens: {args.max_tokens}")
    
    if args.temperature is not None:
        env_vars["AZURE_OPENAI_TEMPERATURE"] = str(args.temperature)
        print(f"  - temperature: {args.temperature}")
    
    if args.top_k:
        env_vars["RAG_TOP_K"] = str(args.top_k)
        print(f"  - top_k: {args.top_k}")
    
    if args.disable_sql:
        env_vars["DB_ENABLED"] = "false"
        print("  - SQL Context: Deshabilitado")
    
    if args.enable_sql:
        env_vars["DB_ENABLED"] = "true"
        print("  - SQL Context: Habilitado")
    
    if args.disable_phase_c:
        env_vars["ENABLE_PHASE_C"] = "false"
        print("  - Fase C: Deshabilitada")
    
    write_env_file(env_vars)
    print()
    print("[OK] Configuracion personalizada aplicada")
    print()


def reset_to_default():
    """Restaura configuración por defecto (sin optimizaciones)."""
    print("="*80)
    print("RESTAURANDO CONFIGURACION POR DEFECTO")
    print("="*80)
    print()
    
    env_vars = read_env_file()
    
    # Remover variables de optimización
    env_vars.pop("OPTIMIZATION_LEVEL", None)
    env_vars.pop("RAG_TOP_K", None)
    env_vars.pop("RAG_CANDIDATE_POOL", None)
    env_vars.pop("ENABLE_PARALLEL_SEARCH", None)
    env_vars.pop("ENABLE_EMBEDDING_CACHE", None)
    env_vars.pop("WORKBOOK_SIMPLIFIED", None)
    env_vars.pop("WORKBOOK_MINIMAL", None)
    env_vars.pop("ENABLE_PHASE_C", None)
    
    # Restaurar valores por defecto
    env_vars["AZURE_OPENAI_MAX_TOKENS"] = "8000"
    env_vars["AZURE_OPENAI_TEMPERATURE"] = "0.7"
    env_vars["DB_ENABLED"] = "true"
    
    write_env_file(env_vars)
    
    print("[OK] Configuracion restaurada a valores por defecto")
    print()


def main():
    parser = argparse.ArgumentParser(
        description="Configurar optimizaciones de performance del pipeline"
    )
    
    parser.add_argument(
        "--show",
        action="store_true",
        help="Mostrar configuración actual"
    )
    
    parser.add_argument(
        "--level",
        type=int,
        choices=[1, 2, 3],
        help="Aplicar nivel de optimización (1=bajo, 2=medio, 3=alto)"
    )
    
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Restaurar configuración por defecto"
    )
    
    parser.add_argument(
        "--custom",
        action="store_true",
        help="Aplicar configuración personalizada"
    )
    
    parser.add_argument(
        "--max-tokens",
        type=int,
        help="Max tokens para LLM"
    )
    
    parser.add_argument(
        "--temperature",
        type=float,
        help="Temperature para LLM (0.0-1.0)"
    )
    
    parser.add_argument(
        "--top-k",
        type=int,
        help="Top K para RAG"
    )
    
    parser.add_argument(
        "--disable-sql",
        action="store_true",
        help="Deshabilitar SQL Context"
    )
    
    parser.add_argument(
        "--enable-sql",
        action="store_true",
        help="Habilitar SQL Context"
    )
    
    parser.add_argument(
        "--disable-phase-c",
        action="store_true",
        help="Deshabilitar Fase C (Recomendacion Dual)"
    )
    
    args = parser.parse_args()
    
    # Si no hay argumentos, mostrar ayuda
    if len(sys.argv) == 1:
        parser.print_help()
        sys.exit(0)
    
    # Ejecutar acción
    if args.show:
        show_current_config()
    
    elif args.level:
        if args.level == 1:
            apply_level_1()
        elif args.level == 2:
            apply_level_2()
        elif args.level == 3:
            apply_level_3()
        show_current_config()
    
    elif args.reset:
        reset_to_default()
        show_current_config()
    
    elif args.custom:
        apply_custom(args)
        show_current_config()
    
    print("[INFO] Reinicia el backend para aplicar los cambios:")
    print()
    print("  backend\\start_backend.ps1")
    print()


if __name__ == "__main__":
    main()
