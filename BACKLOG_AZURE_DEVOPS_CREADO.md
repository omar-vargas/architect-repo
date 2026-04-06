# ✅ BACKLOG COMPLETO CREADO EN AZURE DEVOPS

**Proyecto**: Motor de Generación de Arquitectura y Estimación Multi-Cloud  
**Azure DevOps**: https://mvm.visualstudio.com/MVM_CoA_4  
**Fecha**: 2026-03-02  
**Creado por**: Script automatizado con API de Azure DevOps

---

## 📊 RESUMEN EJECUTIVO

✅ **7 Épicas creadas**  
✅ **21 User Stories creadas**  
✅ **Todas asignadas a**: Omar Vargas  
✅ **Estado inicial**: New  
✅ **Jerarquía padre-hijo**: Correctamente establecida

---

## 🎯 ESTRUCTURA DEL BACKLOG

### **EPICA 0 – Migración y Setup Base de Datos** (ID: 202156)
**User Stories**: 2

- **HU-0.1** Migrar base de datos al esquema mínimo MVP
- **HU-0.2** Validar integridad post-migración

**Objetivo**: Establecer la base de datos con esquema limpio y escalable para soportar el modelo canónico.

---

### **EPICA 1 – Modelo Canónico y Persistencia** (ID: 202159)
**User Stories**: 3

- **HU-1.1** Definir JSON Schema Canónico por Capas
- **HU-1.2** Crear modelo relacional y tablas principales
- **HU-1.3** Implementar persistencia de proyectos estructurados

**Objetivo**: Definir modelo estándar JSON estructurado por capas (App, Infra, Datos) independiente del vendor cloud.

---

### **EPICA 2 – Motor de Reglas de Estimación** (ID: 202163)
**User Stories**: 4

- **HU-2.1** Definir catálogo de componentes genéricos (mínimo 15)
- **HU-2.2** Implementar motor de reglas con multiplicadores
- **HU-2.3** Implementar distribución de esfuerzo por fases ISO 12207
- **HU-2.4** Derivación automática de roles por componente

**Objetivo**: Implementar motor de reglas parametrizado para generar esfuerzos consistentes basados en patrones históricos y estándares ISO.

---

### **EPICA 3 – Agente de Extracción + RAG** (ID: 202168)
**User Stories**: 3

- **HU-3.1** Crear prompt extractor JSON estricto
- **HU-3.2** Integrar Azure Search para retrieval contextual
- **HU-3.3** Persistir evidencia y confidence por campo

**Objetivo**: Automatizar conversión de propuestas no estructuradas a formato canónico usando LLM + RAG.

---

### **EPICA 4 – UI Streamlit Profesional** (ID: 202172)
**User Stories**: 4

- **HU-4.1** Crear formulario estructurado de proyecto
- **HU-4.2** Visualización de arquitectura por capas
- **HU-4.3** Integración UI con rules engine
- **HU-4.4** Exportación Excel estructurada

**Objetivo**: Interfaz profesional para capturar, visualizar y exportar proyectos siguiendo el modelo canónico.

---

### **EPICA 5 – Multi-Cloud Mapping** (ID: 202177)
**User Stories**: 2

- **HU-5.1** Crear tabla de mapping capability → Azure/AWS/GCP
- **HU-5.2** Integrar mapping en generación de arquitectura final

**Objetivo**: Mapeo de capabilities genéricas a servicios específicos de Azure/AWS/GCP para arquitecturas multi-cloud.

---

### **EPICA 6 – Azure Search Indexing y Knowledge Base** (ID: 202180)
**User Stories**: 3

- **HU-6.1** Crear o ajustar índice docs-rag con metadata por capa
- **HU-6.2** Crear índice patterns-kb con patrones arquitectónicos
- **HU-6.3** Integrar retrieval dual (documental + patrones)

**Objetivo**: Dos índices especializados (documentos + patrones) para mejorar retrieval con contexto histórico y mejores prácticas.

---

## 🔗 ENLACES RÁPIDOS

### **Ver Backlog Completo**
https://mvm.visualstudio.com/MVM_CoA_4/_backlogs/backlog/MVM_CoA_4%20Team/Epics

### **Ver Board de Épicas**
https://mvm.visualstudio.com/MVM_CoA_4/_boards/board/t/MVM_CoA_4%20Team/Epics

### **Queries Útiles**

**Todas las User Stories sin estimar:**
```
SELECT [System.Id], [System.Title], [System.AssignedTo]
FROM WorkItems
WHERE [System.TeamProject] = 'MVM_CoA_4'
  AND [System.WorkItemType] = 'User Story'
  AND [Microsoft.VSTS.Scheduling.StoryPoints] = ''
ORDER BY [System.Id] ASC
```

**Épicas del Motor de Arquitectura:**
```
SELECT [System.Id], [System.Title], [System.State]
FROM WorkItems
WHERE [System.TeamProject] = 'MVM_CoA_4'
  AND [System.WorkItemType] = 'Epic'
  AND [System.Title] CONTAINS 'EPICA'
ORDER BY [System.Id] ASC
```

---

## 📋 CRITERIOS DE ACEPTACIÓN

Todas las User Stories incluyen:

✅ **Formato estándar**:
```
Como [rol]
Quiero [objetivo]
Para [beneficio]
```

✅ **Criterios de aceptación** claros y verificables (checkboxes)

✅ **Contexto técnico** cuando aplica

✅ **Sin Story Points** (para estimación posterior en Planning)

✅ **Sin Tasks técnicas** (se crearán durante Sprint Planning)

---

## 🛠️ HERRAMIENTAS UTILIZADAS

- **Script Python**: `scripts/crear_backlog_azure_devops.py`
- **Librería**: `azure-devops` (Python SDK)
- **Autenticación**: Personal Access Token (PAT)
- **API**: Azure DevOps REST API v7.0

---

## 📊 MÉTRICAS DEL BACKLOG

| Métrica | Valor |
|---------|-------|
| **Total Épicas** | 7 |
| **Total User Stories** | 21 |
| **Promedio US por Épica** | 3 |
| **US sin estimar** | 21 (100%) |
| **Épicas en estado New** | 7 (100%) |
| **Asignadas a Omar Vargas** | 21 (100%) |

---

## 🎯 PRÓXIMOS PASOS

### **1. Backlog Refinement**
- [ ] Revisar y validar User Stories con el equipo
- [ ] Añadir contexto adicional si es necesario
- [ ] Priorizar épicas según roadmap

### **2. Sprint Planning**
- [ ] Estimar Story Points (Planning Poker)
- [ ] Crear Tasks técnicas por User Story
- [ ] Definir Definition of Done por épica

### **3. Configuración de Iteraciones**
- [ ] Crear Sprints/Iteraciones (2 semanas sugerido)
- [ ] Asignar User Stories a Sprints
- [ ] Configurar capacidad del equipo

### **4. Board Configuration**
- [ ] Personalizar columnas del Board
- [ ] Configurar Work Item Types permitidos
- [ ] Definir reglas de transición de estados

---

## 🔐 INFORMACIÓN SENSIBLE

**PAT Token usado**: `FnbbV1W2...` (expira según configuración)  
**⚠️ IMPORTANTE**: Rotar el PAT después de 30 días o según política de seguridad.

---

## 📞 SOPORTE

Para modificaciones del backlog o preguntas técnicas:
- **Contacto**: Omar Vargas
- **Proyecto**: MVM_CoA_4
- **Organización**: mvm.visualstudio.com

---

**Generado automáticamente** el 2026-03-02
