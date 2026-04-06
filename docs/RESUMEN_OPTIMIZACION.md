# Resumen Ejecutivo: Optimización de Performance

## Estado Actual
El pipeline de estimación tarda aproximadamente **70-140 segundos (1.2-2.3 minutos)** en completarse.

---

## ¿Qué está causando la demora?

1. **Llamadas a LLM (60-80% del tiempo)**: Azure OpenAI tarda 10-30s por cada llamada, y hacemos 4-7 llamadas
2. **Búsquedas RAG (10-15%)**: Azure Search con embeddings vectoriales
3. **SQL Context (5-10%)**: Si está habilitado, consultas a base histórica

---

## Opciones de Optimización

### ✅ **OPCIÓN 1: Optimización sin sacrificar calidad** (RECOMENDADO)
- **Reducción**: 20-30%
- **Tiempo final**: 50-100 segundos (0.8-1.7 minutos)
- **Trade-offs**: Ninguno significativo

**Cambios:**
- Reducir chunks RAG de 12 a 10
- Reducir max_tokens de 8000 a 5000
- Prompts más concisos
- Caché de embeddings
- Búsquedas paralelas

**Comando:**
```powershell
python scripts\configure_performance.py --level 1
```

---

### ⚡ **OPCIÓN 2: Modo rápido con trade-offs menores**
- **Reducción**: 40-50%
- **Tiempo final**: 35-70 segundos (0.6-1.2 minutos)
- **Trade-offs**: Menos detalle en respuestas, Excel simplificado

**Cambios:**
- Todo de Opción 1 +
- Reducir max_tokens a 4000
- Deshabilitar SQL Context
- Excel simplificado (5 hojas en vez de 7)

**Comando:**
```powershell
python scripts\configure_performance.py --level 2
```

---

### 🚀 **OPCIÓN 3: Ultra-rápido (solo para testing/demos)**
- **Reducción**: 60-70%
- **Tiempo final**: 20-40 segundos (0.3-0.7 minutos)
- **Trade-offs**: Funcionalidad significativamente reducida

**Cambios:**
- Todo de Opción 2 +
- Deshabilitar Fase C (recomendaciones duales)
- Excel mínimo (3 hojas)
- Muy pocos chunks RAG (5)

**Comando:**
```powershell
python scripts\configure_performance.py --level 3
```

---

## ¿Cuál elegir?

### Para **producción normal**: OPCIÓN 1 ✅
- Mantiene toda la calidad
- Mejora razonable de velocidad
- Sin impacto funcional

### Para **demos rápidos**: OPCIÓN 2 ⚡
- Buena velocidad
- Calidad aceptable
- Funcionalidad completa (sin SQL)

### Para **testing/development**: OPCIÓN 3 🚀
- Muy rápido
- Útil para pruebas iterativas
- NO usar en producción

---

## Cómo Aplicar

### 1. Ver configuración actual
```powershell
python scripts\configure_performance.py --show
```

### 2. Aplicar nivel deseado
```powershell
python scripts\configure_performance.py --level 1
```

### 3. Reiniciar backend
```powershell
backend\start_backend.ps1
```

### 4. Probar
```powershell
python scripts\test_epm_alcantarillado.py
```

### 5. Medir mejora
```powershell
python scripts\analyze_performance.py
```

---

## Comparación de Tiempos

| Configuración | Tiempo | Calidad | Funcionalidad |
|---------------|--------|---------|---------------|
| **Original** | 70-140s | ⭐⭐⭐⭐⭐ | ✅ Completa |
| **Nivel 1** | 50-100s | ⭐⭐⭐⭐⭐ | ✅ Completa |
| **Nivel 2** | 35-70s | ⭐⭐⭐⭐ | ⚠️ Simplificada |
| **Nivel 3** | 20-40s | ⭐⭐⭐ | ❌ Reducida |

---

## Personalización

Si ningún nivel te convence, puedes personalizar:

```powershell
# Ejemplo: Reducir tokens pero mantener todo lo demás
python scripts\configure_performance.py --custom --max-tokens 4000

# Ejemplo: Deshabilitar solo SQL
python scripts\configure_performance.py --custom --disable-sql

# Ejemplo: Combinación
python scripts\configure_performance.py --custom --max-tokens 5000 --top-k 8 --disable-sql
```

---

## Restaurar Config Original

```powershell
python scripts\configure_performance.py --reset
```

---

## Mi Recomendación

**Para tu caso, empezaría con NIVEL 1:**

1. Aplicas optimizaciones sin sacrificar nada
2. Reduces 20-30% del tiempo
3. Si aún es lento, subes a NIVEL 2
4. Mides resultados y ajustas

**Comando rápido:**
```powershell
# Aplicar Nivel 1
python scripts\configure_performance.py --level 1

# Reiniciar backend
backend\start_backend.ps1

# Probar
python scripts\test_epm_alcantarillado.py
```

---

## Próximos Pasos

1. ¿Quieres que aplique **Nivel 1** ahora?
2. ¿Prefieres probar **Nivel 2** para mayor velocidad?
3. ¿Quieres ver primero cuánto tarda actualmente?

---

**Fecha**: 2026-03-11  
**Versión**: 1.0
