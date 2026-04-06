"""Servicio para recuperar contexto histórico desde SQL.

Proporciona:
- Matching flexible de proyectos (exact -> LIKE -> fuzzy)
- Carga de datos relacionados (components, effort, roles, team)
- Payload estructurado para enriquecer generación de workbook
"""

from __future__ import annotations

import logging
from difflib import SequenceMatcher
from typing import Any, Optional

from src.domain.models.historical_context import (
    ComponentRecord,
    EffortByPhaseRecord,
    EffortByRoleRecord,
    HistoricalContext,
    HistoricalProject,
    TeamContextRecord,
)
from src.infrastructure.sql_client import SQLClient


class HistoricalSQLContextService:
    """Servicio para recuperar y procesar contexto histórico desde SQL."""
    
    def __init__(
        self,
        sql_client: SQLClient,
        logger: Optional[logging.Logger] = None
    ):
        """
        Initialize service.
        
        Args:
            sql_client: SQL client instance
            logger: Optional logger
        """
        self._sql_client = sql_client
        self._logger = logger or logging.getLogger(self.__class__.__name__)
    
    async def get_context(
        self,
        client_name: str,
        project_name: str,
        top_k: int = 3,
        min_similarity_threshold: float = 0.5
    ) -> HistoricalContext:
        """
        Recupera contexto histórico de proyectos similares.
        
        Estrategia de matching:
        1. Exact match (case-insensitive)
        2. LIKE match (contiene)
        3. Fuzzy match (SequenceMatcher)
        
        Args:
            client_name: Nombre del cliente a buscar
            project_name: Nombre del proyecto a buscar
            top_k: Cantidad máxima de proyectos similares
            min_similarity_threshold: Score mínimo para fuzzy match (0.0-1.0)
            
        Returns:
            HistoricalContext con proyectos similares y datos relacionados
        """
        self._logger.info(
            f"Buscando contexto histórico para: client='{client_name}', project='{project_name}'"
        )
        
        # Paso 1: Buscar proyectos similares
        matched_projects = await self._match_projects(
            client_name=client_name,
            project_name=project_name,
            top_k=top_k,
            min_similarity_threshold=min_similarity_threshold
        )
        
        if not matched_projects:
            self._logger.info("No se encontraron proyectos similares en SQL")
            return HistoricalContext(
                found=False,
                search_client_name=client_name,
                search_project_name=project_name
            )
        
        self._logger.info(f"Encontrados {len(matched_projects)} proyecto(s) similar(es)")
        
        # Paso 2: Cargar datos relacionados
        project_ids = [p.project_id for p in matched_projects]
        
        components = await self._load_components(project_ids)
        effort_phases = await self._load_effort_by_phase(project_ids)
        effort_roles = await self._load_effort_by_role(project_ids)
        team_context = await self._load_team_context(project_ids)
        
        context = HistoricalContext(
            found=True,
            search_client_name=client_name,
            search_project_name=project_name,
            matched_projects=matched_projects,
            components=components,
            effort_by_phase=effort_phases,
            effort_by_role=effort_roles,
            team_context=team_context
        )
        
        self._logger.info(f"Contexto histórico recuperado: {context.to_summary()}")
        
        return context
    
    async def _match_projects(
        self,
        client_name: str,
        project_name: str,
        top_k: int,
        min_similarity_threshold: float
    ) -> list[HistoricalProject]:
        """
        Busca proyectos similares con matching flexible.
        
        Returns:
            Lista de proyectos ordenados por similarity_score (descendente)
        """
        # Paso 1: Exact match
        projects = await self._exact_match(client_name, project_name)
        if projects:
            self._logger.info(f"Exact match: {len(projects)} proyecto(s)")
            for p in projects:
                p.similarity_score = 1.0
                p.match_reason = "exact match"
            return projects[:top_k]
        
        # Paso 2: LIKE match (contiene)
        projects = await self._like_match(client_name, project_name)
        if projects:
            self._logger.info(f"LIKE match: {len(projects)} proyecto(s)")
            # Calcular similarity basado en longitud de match
            for p in projects:
                # Similarity basado en cuánto del string original está en el resultado
                client_sim = self._calculate_similarity(client_name, p.client_name)
                project_sim = self._calculate_similarity(project_name, p.project_name)
                p.similarity_score = (client_sim + project_sim) / 2
                p.match_reason = "partial match (LIKE)"
            
            # Ordenar por score
            projects.sort(key=lambda x: x.similarity_score, reverse=True)
            return projects[:top_k]
        
        # Paso 3: Fuzzy match
        projects = await self._fuzzy_match(
            client_name, 
            project_name, 
            min_similarity_threshold
        )
        if projects:
            self._logger.info(f"Fuzzy match: {len(projects)} proyecto(s)")
            return projects[:top_k]
        
        self._logger.info("No se encontraron matches con ninguna estrategia")
        return []
    
    async def _exact_match(
        self,
        client_name: str,
        project_name: str
    ) -> list[HistoricalProject]:
        """Exact match (case-insensitive) en ClientName, ProjectName o Process."""
        query = """
        SELECT 
            ProjectId as project_id,
            ClientName as client_name,
            ProjectName as project_name,
            Sector as sector,
            CloudTarget as project_type,
            ComplexityOverall as complexity_level,
            StartDate as start_date,
            EndDate as end_date,
            0 as total_effort_hours,
            0 as team_size
        FROM dbo.Project
        WHERE LOWER(ClientName) = LOWER(?)
        OR LOWER(ProjectName) = LOWER(?)
        OR LOWER(Process) = LOWER(?)
        """
        
        try:
            results = await self._sql_client.execute_query(
                query,
                params=(client_name, project_name, project_name)
            )
            return [HistoricalProject(**r) for r in results]
        except Exception as e:
            self._logger.warning(f"Exact match failed: {e}")
            return []
    
    async def _like_match(
        self,
        client_name: str,
        project_name: str
    ) -> list[HistoricalProject]:
        """LIKE match (contiene) en ClientName, ProjectName o Process."""
        query = """
        SELECT 
            ProjectId as project_id,
            ClientName as client_name,
            ProjectName as project_name,
            Sector as sector,
            CloudTarget as project_type,
            ComplexityOverall as complexity_level,
            StartDate as start_date,
            EndDate as end_date,
            0 as total_effort_hours,
            0 as team_size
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
        
        try:
            results = await self._sql_client.execute_query(
                query,
                params=(client_name, client_name, project_name, project_name, project_name, project_name)
            )
            return [HistoricalProject(**r) for r in results]
        except Exception as e:
            self._logger.warning(f"LIKE match failed: {e}")
            return []
    
    async def _fuzzy_match(
        self,
        client_name: str,
        project_name: str,
        min_threshold: float
    ) -> list[HistoricalProject]:
        """
        Fuzzy match usando SequenceMatcher.
        
        Carga todos los proyectos y calcula similarity en memoria
        considerando ClientName, ProjectName y Process.
        """
        query = """
        SELECT 
            ProjectId as project_id,
            ClientName as client_name,
            ProjectName as project_name,
            Process as process,
            Sector as sector,
            CloudTarget as project_type,
            ComplexityOverall as complexity_level,
            StartDate as start_date,
            EndDate as end_date,
            0 as total_effort_hours,
            0 as team_size
        FROM dbo.Project
        """
        
        try:
            all_projects_raw = await self._sql_client.execute_query(query)
            
            # Calcular similarity para cada proyecto
            projects_with_score = []
            for proj_data in all_projects_raw:
                client_sim = self._calculate_similarity(
                    client_name, 
                    proj_data.get("client_name", "")
                )
                project_sim = self._calculate_similarity(
                    project_name, 
                    proj_data.get("project_name", "")
                )
                # Calcular similarity con Process también
                process_sim = self._calculate_similarity(
                    project_name,
                    proj_data.get("process", "")
                )
                
                # Tomar el máximo entre project_name y process para dar más flexibilidad
                max_project_sim = max(project_sim, process_sim)
                avg_sim = (client_sim + max_project_sim) / 2
                
                if avg_sim >= min_threshold:
                    proj = HistoricalProject(**proj_data)
                    proj.similarity_score = avg_sim
                    proj.match_reason = f"fuzzy match (client:{client_sim:.2f}, project/process:{max_project_sim:.2f})"
                    projects_with_score.append(proj)
            
            # Ordenar por score
            projects_with_score.sort(key=lambda x: x.similarity_score, reverse=True)
            
            return projects_with_score
            
        except Exception as e:
            self._logger.warning(f"Fuzzy match failed: {e}")
            return []
    
    def _calculate_similarity(self, str1: str, str2: str) -> float:
        """
        Calcula similarity entre dos strings usando SequenceMatcher.
        
        Returns:
            Score entre 0.0 y 1.0
        """
        if not str1 or not str2:
            return 0.0
        
        # Normalizar: lowercase y trim
        s1 = str1.lower().strip()
        s2 = str2.lower().strip()
        
        return SequenceMatcher(None, s1, s2).ratio()
    
    async def _load_components(
        self,
        project_ids: list[int]
    ) -> list[ComponentRecord]:
        """Carga componentes de los proyectos seleccionados."""
        if not project_ids:
            return []
        
        # Build IN clause
        placeholders = ",".join("?" * len(project_ids))
        query = f"""
        SELECT 
            ComponentId as component_id,
            ProjectId as project_id,
            Technology as component_name,
            ComponentType as component_type,
            Technology as technology,
            '' as description,
            0 as effort_hours
        FROM dbo.Component
        WHERE ProjectId IN ({placeholders})
        """
        
        try:
            results = await self._sql_client.execute_query(
                query,
                params=tuple(project_ids)
            )
            self._logger.info(f"Loaded {len(results)} component(s)")
            return [ComponentRecord(**r) for r in results]
        except Exception as e:
            self._logger.warning(f"Failed to load components: {e}")
            return []
    
    async def _load_effort_by_phase(
        self,
        project_ids: list[int]
    ) -> list[EffortByPhaseRecord]:
        """Carga esfuerzo por fase de los proyectos seleccionados."""
        if not project_ids:
            return []
        
        placeholders = ",".join("?" * len(project_ids))
        query = f"""
        SELECT 
            EffortPhaseId as effort_phase_id,
            ProjectId as project_id,
            Phase as phase_name,
            1 as phase_order,
            0 as duration_weeks,
            HoursEstimated as effort_hours,
            '' as deliverables
        FROM dbo.EffortPhase
        WHERE ProjectId IN ({placeholders})
        ORDER BY ProjectId, Phase
        """
        
        try:
            results = await self._sql_client.execute_query(
                query,
                params=tuple(project_ids)
            )
            self._logger.info(f"Loaded {len(results)} effort_by_phase record(s)")
            return [EffortByPhaseRecord(**r) for r in results]
        except Exception as e:
            self._logger.warning(f"Failed to load effort_by_phase: {e}")
            return []
    
    async def _load_effort_by_role(
        self,
        project_ids: list[int]
    ) -> list[EffortByRoleRecord]:
        """Carga esfuerzo por rol de los proyectos seleccionados."""
        if not project_ids:
            return []
        
        placeholders = ",".join("?" * len(project_ids))
        query = f"""
        SELECT 
            EffortRoleId as effort_role_id,
            ProjectId as project_id,
            Role as role_name,
            Seniority as seniority,
            1 as quantity,
            0.8 as dedication,
            0 as duration_weeks,
            HoursEstimated as effort_hours
        FROM dbo.EffortRole
        WHERE ProjectId IN ({placeholders})
        """
        
        try:
            results = await self._sql_client.execute_query(
                query,
                params=tuple(project_ids)
            )
            self._logger.info(f"Loaded {len(results)} effort_by_role record(s)")
            return [EffortByRoleRecord(**r) for r in results]
        except Exception as e:
            self._logger.warning(f"Failed to load effort_by_role: {e}")
            return []
    
    async def _load_team_context(
        self,
        project_ids: list[int]
    ) -> list[TeamContextRecord]:
        """Carga contexto de equipo de los proyectos seleccionados."""
        if not project_ids:
            return []
        
        placeholders = ",".join("?" * len(project_ids))
        query = f"""
        SELECT 
            TeamContextId as team_context_id,
            ProjectId as project_id,
            'team_composition' as context_type,
            'team_size' as context_key,
            CAST(TeamSize AS NVARCHAR) as context_value,
            '' as notes
        FROM dbo.TeamContext
        WHERE ProjectId IN ({placeholders})
        """
        
        try:
            results = await self._sql_client.execute_query(
                query,
                params=tuple(project_ids)
            )
            self._logger.info(f"Loaded {len(results)} team_context record(s)")
            return [TeamContextRecord(**r) for r in results]
        except Exception as e:
            self._logger.warning(f"Failed to load team_context: {e}")
            return []
