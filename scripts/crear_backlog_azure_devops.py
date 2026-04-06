"""
Script para crear estructura completa de backlog en Azure DevOps.

Proyecto: Motor de Generación de Arquitectura y Estimación Multi-Cloud
Organización: mvm.visualstudio.com
Proyecto: MVM_CoA_4
"""

import asyncio
import os
from typing import Dict, List, Optional
from azure.devops.connection import Connection
from azure.devops.v7_0.work_item_tracking.models import (
    JsonPatchOperation,
    Wiql
)
from msrest.authentication import BasicAuthentication

# ==============================================================================
# CONFIGURACIÓN
# ==============================================================================

ORGANIZATION_URL = "https://mvm.visualstudio.com"
PROJECT_NAME = "MVM_CoA_4"
PERSONAL_ACCESS_TOKEN = os.getenv("AZURE_DEVOPS_PAT", "")  # Configurar en .env
ASSIGNED_TO = os.getenv("AZURE_DEVOPS_USER", "Omar Vargas")  # Tu nombre en Azure DevOps

# ==============================================================================
# ESTRUCTURA DE ÉPICAS Y USER STORIES
# ==============================================================================

BACKLOG_STRUCTURE = {
    "EPICA 0 – Migración y Setup Base de Datos": {
        "description": """Como equipo técnico
Queremos migrar la base de datos al esquema mínimo MVP
Para tener una estructura de datos limpia y escalable que soporte el modelo canónico""",
        "user_stories": [
            {
                "title": "HU-0.1 Migrar base de datos al esquema mínimo MVP",
                "description": """Como desarrollador backend
Quiero migrar la base de datos actual al esquema mínimo MVP
Para tener una estructura de datos limpia que soporte el modelo canónico

**Contexto:**
- Actualmente tenemos datos históricos sin estructura formal
- Necesitamos tablas base: proyectos, componentes, estimaciones, arquitecturas

**Criterios de Aceptación:**
- [ ] Script de migración SQL creado y versionado
- [ ] Tablas principales creadas: projects, components, estimations, architectures
- [ ] Datos históricos migrados correctamente (100% integridad)
- [ ] Foreign keys y constraints aplicados
- [ ] Índices creados en campos de búsqueda frecuente
- [ ] Script de rollback disponible
- [ ] Documentación de esquema actualizada""",
            },
            {
                "title": "HU-0.2 Validar integridad post-migración",
                "description": """Como QA Engineer
Quiero validar la integridad de los datos post-migración
Para asegurar que no se perdió información crítica

**Criterios de Aceptación:**
- [ ] Script de validación ejecutado sin errores
- [ ] Conteo de registros pre/post coincide
- [ ] Relaciones padre-hijo validadas
- [ ] Queries de test ejecutadas correctamente
- [ ] Reporte de validación generado
- [ ] 100% de datos críticos verificados""",
            },
        ],
    },
    "EPICA 1 – Modelo Canónico y Persistencia": {
        "description": """Como arquitecto de software
Queremos definir un modelo canónico JSON estructurado por capas
Para tener una representación estándar de proyectos independiente del vendor cloud""",
        "user_stories": [
            {
                "title": "HU-1.1 Definir JSON Schema Canónico por Capas",
                "description": """Como arquitecto de software
Quiero definir un JSON Schema canónico estructurado por capas (App, Infra, Datos)
Para tener una representación estándar de proyectos

**Capas del Modelo:**
1. **Capa de Aplicaciones**: componentes lógicos (Frontend, APIs, Servicios)
2. **Capa de Infraestructura**: hosting, networking, seguridad
3. **Capa de Datos**: bases de datos, esquemas, volúmenes

**Criterios de Aceptación:**
- [ ] JSON Schema definido con 3 capas principales
- [ ] Esquema validado con ejemplos de 5 proyectos reales
- [ ] Documentación de estructura publicada
- [ ] Campos obligatorios vs opcionales definidos
- [ ] Enumeraciones de valores permitidos documentadas
- [ ] Esquema versionado (v1.0.0)
- [ ] Ejemplos de JSON válidos en /docs/""",
            },
            {
                "title": "HU-1.2 Crear modelo relacional y tablas principales",
                "description": """Como desarrollador backend
Quiero crear el modelo relacional que persista el JSON canónico
Para almacenar proyectos de forma eficiente y consultable

**Tablas Principales:**
- projects (metadata general)
- project_layers (aplicaciones, infraestructura, datos)
- components (componentes técnicos por capa)
- integrations (integraciones entre componentes)
- estimations (esfuerzos por componente)

**Criterios de Aceptación:**
- [ ] Modelo ER diseñado y aprobado
- [ ] Tablas creadas con PKs, FKs y constraints
- [ ] Índices optimizados para búsquedas comunes
- [ ] Triggers para auditoría implementados
- [ ] Vistas materializadas para reportes
- [ ] Migration scripts versionados con Alembic
- [ ] Documentación de modelo actualizada""",
            },
            {
                "title": "HU-1.3 Implementar persistencia de proyectos estructurados",
                "description": """Como desarrollador backend
Quiero implementar la capa de persistencia para proyectos canónicos
Para guardar y recuperar proyectos estructurados

**Criterios de Aceptación:**
- [ ] Repository pattern implementado
- [ ] CRUD completo de proyectos funcionando
- [ ] Serialización JSON ↔ modelo relacional
- [ ] Validación con JSON Schema en escritura
- [ ] Queries optimizadas para lectura
- [ ] Tests unitarios con >90% cobertura
- [ ] Tests de integración con BD real
- [ ] Logging de operaciones implementado""",
            },
        ],
    },
    "EPICA 2 – Motor de Reglas de Estimación": {
        "description": """Como líder técnico
Queremos implementar un motor de reglas parametrizado para estimación
Para generar esfuerzos consistentes basados en patrones históricos y estándares de la industria""",
        "user_stories": [
            {
                "title": "HU-2.1 Definir catálogo de componentes genéricos (mínimo 15)",
                "description": """Como arquitecto de soluciones
Quiero definir un catálogo de al menos 15 componentes técnicos genéricos
Para estandarizar las estimaciones independiente del cloud provider

**Componentes Mínimos Requeridos:**

**Capa Aplicaciones (5):**
1. Frontend Web (SPA/MPA)
2. API REST
3. Servicio de Autenticación
4. Motor de Reglas de Negocio
5. Servicio de Notificaciones

**Capa Infraestructura (5):**
6. App Service / Compute
7. Kubernetes Cluster
8. API Gateway
9. Load Balancer
10. CDN

**Capa Datos (5):**
11. Base de Datos SQL Transaccional
12. Base de Datos NoSQL
13. Cache Distribuido
14. Data Lake / Storage
15. Message Queue

**Criterios de Aceptación:**
- [ ] Catálogo de mínimo 15 componentes definido
- [ ] Cada componente tiene effort_base_hours (req, dev, qa)
- [ ] Tecnologías soportadas por componente documentadas
- [ ] Multiplicadores de complejidad definidos (0.8 - 2.5x)
- [ ] Catálogo almacenado en BD (tabla components_catalog)
- [ ] JSON exportable con el catálogo completo
- [ ] Documentación publicada en /docs/components_catalog.md""",
            },
            {
                "title": "HU-2.2 Implementar motor de reglas con multiplicadores",
                "description": """Como desarrollador backend
Quiero implementar un motor de reglas que calcule esfuerzos con multiplicadores
Para generar estimaciones parametrizadas consistentes

**Multiplicadores Soportados:**
- Complejidad (baja: 0.8x, media: 1.0x, alta: 1.5x, muy_alta: 2.0x)
- Integraciones (+15% por integración adicional)
- Experiencia del equipo (senior: 0.85x, mid: 1.0x, junior: 1.3x)
- Tecnología nueva (+20% si es nueva para el equipo)
- Requisitos de seguridad/compliance (+10% a +30%)

**Criterios de Aceptación:**
- [ ] Clase RulesEngine implementada
- [ ] Método calculate_effort() funcional
- [ ] Multiplicadores configurables desde BD
- [ ] Validación de rangos de multiplicadores
- [ ] Logging de cálculos para auditoría
- [ ] Tests unitarios con 15+ casos
- [ ] Tests de regresión con datos históricos
- [ ] API endpoint /estimate/component funcionando""",
            },
            {
                "title": "HU-2.3 Implementar distribución de esfuerzo por fases ISO 12207",
                "description": """Como líder técnico
Quiero implementar distribución automática de esfuerzo según ISO/IEC 12207
Para alinear estimaciones con estándares de la industria

**Distribución Estándar ISO 12207:**
- Requisitos: 15% del esfuerzo total
- Desarrollo: 50% del esfuerzo total
- Calidad (Testing): 25% del esfuerzo total
- Despliegue: 10% del esfuerzo total

**Criterios de Aceptación:**
- [ ] Distribución ISO 12207 implementada como default
- [ ] Posibilidad de ajustar porcentajes por proyecto
- [ ] Validación que suma = 100%
- [ ] Aplicación automática a componentes nuevos
- [ ] Reporte de distribución por fase generado
- [ ] Tests que validan ratios estándar
- [ ] Documentación de estándar en código""",
            },
            {
                "title": "HU-2.4 Derivación automática de roles por componente",
                "description": """Como líder técnico
Quiero derivar automáticamente los roles necesarios según componentes
Para generar planes de staffing consistentes

**Mapeo Componente -> Roles:**
- Frontend Web -> Frontend Developer, UI/UX Designer
- API REST -> Backend Developer, API Architect
- Base Datos -> DBA, Data Architect
- Kubernetes -> DevOps Engineer, Cloud Architect
- Security -> Security Engineer

**Criterios de Aceptación:**
- [ ] Tabla component_roles_mapping creada
- [ ] Al menos 15 componentes tienen roles asociados
- [ ] Método derive_roles() implementado
- [ ] Cálculo de FTE por rol funcionando
- [ ] Consideración de solapamiento de roles
- [ ] Reporte de equipo generado automáticamente
- [ ] Tests con 10+ combinaciones de componentes""",
            },
        ],
    },
    "EPICA 3 – Agente de Extracción + RAG": {
        "description": """Como ingeniero de IA
Queremos implementar un agente de extracción con RAG para parsear propuestas
Para automatizar la conversión de documentos no estructurados a formato canónico""",
        "user_stories": [
            {
                "title": "HU-3.1 Crear prompt extractor JSON estricto",
                "description": """Como ingeniero de IA
Quiero crear un prompt de extracción que genere JSON canónico estricto
Para convertir propuestas técnicas en formato estructurado

**Criterios de Aceptación:**
- [ ] Prompt system con JSON Schema embebido
- [ ] Validación estricta de salida LLM
- [ ] Manejo de errores de parsing
- [ ] Retry logic con corrección automática
- [ ] Ejemplos few-shot en prompt (3-5)
- [ ] Tests con 20+ propuestas reales
- [ ] Tasa de éxito >95% en validación JSON
- [ ] Documentación de prompt versionada""",
            },
            {
                "title": "HU-3.2 Integrar Azure Search para retrieval contextual",
                "description": """Como ingeniero de IA
Quiero integrar Azure Search para retrieval de proyectos similares
Para mejorar la precisión de extracción con contexto histórico

**Criterios de Aceptación:**
- [ ] Índice azure-search configurado
- [ ] Query vectorial por similitud funcional
- [ ] Top-K proyectos similares recuperados
- [ ] Contexto inyectado en prompt LLM
- [ ] Metadata de scoring guardada
- [ ] Tests de relevancia con métricas NDCG
- [ ] Latencia de búsqueda <500ms
- [ ] Fallback si Azure Search no disponible""",
            },
            {
                "title": "HU-3.3 Persistir evidencia y confidence por campo",
                "description": """Como ingeniero de IA
Quiero persistir la evidencia textual y confidence score por cada campo extraído
Para tener trazabilidad y auditoría de extracción

**Criterios de Aceptación:**
- [ ] Tabla extraction_evidence creada
- [ ] Por cada campo: texto_fuente, confidence, page_number
- [ ] Threshold de confidence configurable (default: 0.7)
- [ ] Campos con confidence <0.7 marcados para revisión
- [ ] UI muestra evidencia en hover/tooltip
- [ ] Reporte de calidad de extracción generado
- [ ] Tests de auditoría implementados""",
            },
        ],
    },
    "EPICA 4 – UI Streamlit Profesional": {
        "description": """Como product manager
Queremos una UI Streamlit profesional y estructurada
Para permitir a usuarios ingresar y visualizar proyectos de forma intuitiva""",
        "user_stories": [
            {
                "title": "HU-4.1 Crear formulario estructurado de proyecto",
                "description": """Como desarrollador frontend
Quiero crear un formulario Streamlit estructurado por capas
Para capturar proyectos siguiendo el modelo canónico

**Secciones del Formulario:**
1. Información General (nombre, cliente, sector)
2. Capa de Aplicaciones (componentes lógicos)
3. Capa de Infraestructura (hosting, networking)
4. Capa de Datos (bases de datos, volúmenes)
5. Integraciones (entre componentes)

**Criterios de Aceptación:**
- [ ] Formulario multi-sección implementado
- [ ] Validación de campos obligatorios
- [ ] Autocompletado de componentes del catálogo
- [ ] Guardado automático en BD
- [ ] Modo edición de proyectos existentes
- [ ] Exportación de proyecto a JSON
- [ ] Tests de UI con Selenium/Playwright
- [ ] Responsive design (mobile/tablet)""",
            },
            {
                "title": "HU-4.2 Visualización de arquitectura por capas",
                "description": """Como arquitecto de soluciones
Quiero visualizar la arquitectura del proyecto por capas
Para entender rápidamente la estructura técnica

**Visualizaciones Requeridas:**
- Diagrama de capas (Aplicaciones, Infraestructura, Datos)
- Diagrama de componentes por capa
- Diagrama de integraciones (flujo de datos)
- Resumen de tecnologías usadas

**Criterios de Aceptación:**
- [ ] Visualización con Plotly/Graphviz implementada
- [ ] Diagrama exportable a PNG/SVG
- [ ] Zoom y pan en diagramas interactivos
- [ ] Color coding por tipo de componente
- [ ] Leyenda explicativa visible
- [ ] Actualización en tiempo real al editar
- [ ] Tests de rendering implementados""",
            },
            {
                "title": "HU-4.3 Integración UI con rules engine",
                "description": """Como usuario final
Quiero que la UI calcule automáticamente estimaciones al agregar componentes
Para ver esfuerzos en tiempo real mientras diseño

**Criterios de Aceptación:**
- [ ] Cálculo automático al agregar componente
- [ ] Visualización de esfuerzo por fase (req, dev, qa)
- [ ] Resumen de esfuerzo total en sidebar
- [ ] Breakdown de esfuerzo por capa
- [ ] Comparación con proyectos similares
- [ ] Ajuste manual de multiplicadores
- [ ] Guardado de ajustes personalizados
- [ ] Tests de integración UI-backend""",
            },
            {
                "title": "HU-4.4 Exportación Excel estructurada",
                "description": """Como líder comercial
Quiero exportar proyectos a Excel con formato profesional
Para compartir propuestas con clientes

**Hojas del Excel:**
1. Resumen Ejecutivo
2. Arquitectura por Capas
3. Estimación de Esfuerzo
4. Plan de Equipo
5. Cronograma
6. Riesgos

**Criterios de Aceptación:**
- [ ] Exportación a .xlsx funcional
- [ ] Formato profesional con estilos
- [ ] Gráficos embebidos (barras, torta)
- [ ] Logotipos y branding aplicado
- [ ] Validación de datos en celdas
- [ ] Fórmulas de Excel preservadas
- [ ] Tests de generación con 10+ proyectos
- [ ] Tamaño de archivo <5 MB""",
            },
        ],
    },
    "EPICA 5 – Multi-Cloud Mapping": {
        "description": """Como arquitecto cloud
Queremos un mapeo de capabilities genéricas a servicios Azure/AWS/GCP
Para generar arquitecturas multi-cloud equivalentes""",
        "user_stories": [
            {
                "title": "HU-5.1 Crear tabla de mapping capability -> Azure/AWS/GCP",
                "description": """Como arquitecto cloud
Quiero una tabla de mapeo de capabilities a servicios por proveedor
Para traducir arquitecturas entre clouds

**Estructura de Mapping:**
```
Capability: "Managed Kubernetes"
├─ Azure: "AKS (Azure Kubernetes Service)"
├─ AWS: "EKS (Elastic Kubernetes Service)"
└─ GCP: "GKE (Google Kubernetes Engine)"

Capability: "Serverless Functions"
├─ Azure: "Azure Functions"
├─ AWS: "AWS Lambda"
└─ GCP: "Cloud Functions"
```

**Criterios de Aceptación:**
- [ ] Tabla cloud_service_mapping creada
- [ ] Mínimo 30 capabilities mapeadas
- [ ] Servicios equivalentes validados por expertos
- [ ] Notas de diferencias/limitaciones documentadas
- [ ] Pricing tier mapping incluido
- [ ] API endpoint /mapping/{capability} funcional
- [ ] Tests de equivalencia implementados
- [ ] Documentación publicada en /docs/cloud_mapping.md""",
            },
            {
                "title": "HU-5.2 Integrar mapping en generación de arquitectura final",
                "description": """Como usuario final
Quiero que la arquitectura generada incluya opciones multi-cloud
Para evaluar alternativas de proveedores

**Criterios de Aceptación:**
- [ ] UI tiene selector de cloud provider (Azure/AWS/GCP/Multi)
- [ ] Generación de arquitectura por provider
- [ ] Comparativa lado a lado de servicios
- [ ] Estimación de costos por provider (aproximada)
- [ ] Exportación de arquitectura multi-cloud
- [ ] Marcado de servicios sin equivalente directo
- [ ] Tests con 10+ proyectos multi-cloud
- [ ] Documentación de limitaciones por provider""",
            },
        ],
    },
    "EPICA 6 – Azure Search Indexing y Knowledge Base": {
        "description": """Como ingeniero de datos
Queremos dos índices especializados en Azure Search
Para mejorar el retrieval con documentos y patrones arquitectónicos""",
        "user_stories": [
            {
                "title": "HU-6.1 Crear o ajustar índice docs-rag con metadata por capa",
                "description": """Como ingeniero de datos
Quiero crear/ajustar el índice docs-rag con metadata de capas
Para mejorar la búsqueda de proyectos por tipo de componente

**Metadata Adicional:**
- layer_type: "aplicacion" | "infraestructura" | "datos"
- component_type: según catálogo
- technology_stack: lista de tecnologías
- complexity_level: "baja" | "media" | "alta"
- project_domain: "fintech" | "ecommerce" | "iot" | etc.

**Criterios de Aceptación:**
- [ ] Índice docs-rag creado/actualizado
- [ ] Campos de metadata indexados
- [ ] Búsqueda por facetas funcional
- [ ] Vectorización con text-embedding-ada-002
- [ ] Script de indexación masiva ejecutado
- [ ] >500 documentos históricos indexados
- [ ] Tests de búsqueda con precision >0.8
- [ ] Documentación de esquema publicada""",
            },
            {
                "title": "HU-6.2 Crear índice patterns-kb con patrones arquitectónicos",
                "description": """Como arquitecto de soluciones
Quiero un índice dedicado a patrones arquitectónicos
Para recuperar mejores prácticas y decisiones de diseño

**Contenido del Índice:**
- Patrones de arquitectura (Microservicios, Event-Driven, Layered, etc.)
- Decisiones arquitectónicas (ADRs)
- Trade-offs documentados
- Anti-patrones a evitar
- Referencias a documentación oficial

**Criterios de Aceptación:**
- [ ] Índice patterns-kb creado
- [ ] Mínimo 50 patrones arquitectónicos indexados
- [ ] Cada patrón tiene: descripción, cuándo usar, pros/cons
- [ ] Búsqueda por similitud funcional
- [ ] Ranking por relevancia y popularidad
- [ ] API endpoint /patterns/search funcional
- [ ] Tests de retrieval con métricas MRR
- [ ] Documentación de patrones publicada""",
            },
            {
                "title": "HU-6.3 Integrar retrieval dual (documental + patrones)",
                "description": """Como ingeniero de IA
Quiero integrar retrieval dual desde ambos índices
Para enriquecer el contexto del agente de extracción

**Flujo de Retrieval:**
1. Query del usuario -> embedding
2. Busqueda en docs-rag (proyectos similares)
3. Busqueda en patterns-kb (patrones aplicables)
4. Fusión de resultados con re-ranking
5. Inyección en prompt del agente

**Criterios de Aceptación:**
- [ ] Método dual_retrieval() implementado
- [ ] Re-ranking con RRF (Reciprocal Rank Fusion)
- [ ] Top-5 docs + Top-3 patterns recuperados
- [ ] Latencia total <1 segundo
- [ ] Caching de búsquedas frecuentes
- [ ] Logging de queries y resultados
- [ ] Tests de integración end-to-end
- [ ] Métricas de mejora vs. retrieval simple""",
            },
        ],
    },
}

# ==============================================================================
# FUNCIONES AUXILIARES
# ==============================================================================

def get_credentials():
    """Obtiene credenciales para Azure DevOps."""
    if not PERSONAL_ACCESS_TOKEN:
        raise ValueError(
            "AZURE_DEVOPS_PAT no configurado. "
            "Ejecuta: export AZURE_DEVOPS_PAT='tu_pat_token'"
        )
    
    credentials = BasicAuthentication('', PERSONAL_ACCESS_TOKEN)
    return Connection(base_url=ORGANIZATION_URL, creds=credentials)


def create_work_item(
    wit_client,
    project: str,
    work_item_type: str,
    title: str,
    description: str,
    assigned_to: Optional[str] = None,
    parent_id: Optional[int] = None
) -> int:
    """
    Crea un work item en Azure DevOps.
    
    Args:
        wit_client: Cliente de Work Item Tracking
        project: Nombre del proyecto
        work_item_type: Tipo (Epic, Feature, User Story)
        title: Título del work item
        description: Descripción
        assigned_to: Usuario asignado
        parent_id: ID del padre (para jerarquía)
    
    Returns:
        ID del work item creado
    """
    document = [
        JsonPatchOperation(
            op="add",
            path="/fields/System.Title",
            value=title
        ),
        JsonPatchOperation(
            op="add",
            path="/fields/System.Description",
            value=description
        ),
        JsonPatchOperation(
            op="add",
            path="/fields/System.State",
            value="New"
        ),
    ]
    
    # Asignar usuario
    if assigned_to:
        document.append(
            JsonPatchOperation(
                op="add",
                path="/fields/System.AssignedTo",
                value=assigned_to
            )
        )
    
    # Establecer relación padre-hijo
    if parent_id:
        document.append(
            JsonPatchOperation(
                op="add",
                path="/relations/-",
                value={
                    "rel": "System.LinkTypes.Hierarchy-Reverse",
                    "url": f"{ORGANIZATION_URL}/{project}/_apis/wit/workitems/{parent_id}",
                    "attributes": {
                        "comment": "Parent-child relationship"
                    }
                }
            )
        )
    
    # Crear work item
    work_item = wit_client.create_work_item(
        document=document,
        project=project,
        type=work_item_type
    )
    
    return work_item.id


async def create_complete_backlog():
    """Crea la estructura completa de backlog."""
    
    print("[*] Iniciando creacion de backlog en Azure DevOps...")
    print(f"[*] Proyecto: {PROJECT_NAME}")
    print(f"[*] Organizacion: {ORGANIZATION_URL}")
    print()
    
    # Conectar a Azure DevOps
    connection = get_credentials()
    wit_client = connection.clients.get_work_item_tracking_client()
    
    epic_count = 0
    story_count = 0
    
    # Crear cada épica y sus user stories
    for epic_title, epic_data in BACKLOG_STRUCTURE.items():
        print(f"[+] Creando: {epic_title}")
        
        # Crear épica
        epic_id = create_work_item(
            wit_client=wit_client,
            project=PROJECT_NAME,
            work_item_type="Epic",
            title=epic_title,
            description=epic_data["description"],
            assigned_to=ASSIGNED_TO
        )
        
        epic_count += 1
        print(f"   [OK] Epic creada (ID: {epic_id})")
        
        # Crear user stories bajo esta épica
        for story in epic_data["user_stories"]:
            story_id = create_work_item(
                wit_client=wit_client,
                project=PROJECT_NAME,
                work_item_type="User Story",
                title=story["title"],
                description=story["description"],
                assigned_to=ASSIGNED_TO,
                parent_id=epic_id
            )
            
            story_count += 1
            print(f"   [OK] User Story creada: {story['title']} (ID: {story_id})")
        
        print()
    
    print("=" * 80)
    print("[SUCCESS] BACKLOG CREADO EXITOSAMENTE!")
    print(f"   [*] Total Epicas: {epic_count}")
    print(f"   [*] Total User Stories: {story_count}")
    print()
    print(f"[*] Ver backlog en: {ORGANIZATION_URL}/{PROJECT_NAME}/_backlogs")
    print("=" * 80)


# ==============================================================================
# MAIN
# ==============================================================================

if __name__ == "__main__":
    asyncio.run(create_complete_backlog())
