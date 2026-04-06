"""Staffing Agent - converts effort into staffing plan with roles and allocations."""

import json
from typing import Any

from src.agents.base_agent import BaseAgent
from src.domain.enums import ProjectPhase, RoleType
from src.domain.state.project_estimation_state import ProjectEstimationState
from src.domain.state.staffing_plan import PhaseStaffing, RoleAllocation, StaffingPlan
from src.shared.utils import extract_json_from_text


class StaffingAgent(BaseAgent):
    """
    Agent responsible for staffing plan generation.
    
    Converts effort metrics into:
    - Role allocations with FTE counts
    - Phase-based staffing
    - Project duration
    - Cost estimates
    """

    @property
    def name(self) -> str:
        """Agent name identifier."""
        return "staffing"

    def validate_input(self, state: ProjectEstimationState) -> bool:
        """Validate required sections exist."""
        self._validate_section_exists(state, "estimation_metrics")
        return True

    async def _build_prompt(self, state: ProjectEstimationState) -> tuple[str, str]:
        """Build prompts for staffing plan generation."""
        metrics = state.estimation_metrics
        assert metrics is not None

        system_prompt = """You are a resource planning specialist creating staffing plans.

Generate JSON with:
- role_allocations: array of {role: [project_manager/solution_architect/technical_lead/senior_developer/developer/qa_engineer/devops_engineer/ui_ux_designer/business_analyst/data_engineer/ml_engineer], count: int, effort_hours: float, hourly_rate: float, allocation_percentage: float, start_phase, end_phase, responsibilities: []}
- phase_staffing: array of {phase, duration_weeks: int, roles: [similar to role_allocations]}
- total_project_duration_weeks: int
- ramp_up_strategy: string
- ramp_down_strategy: string
- skills_required: array
- training_needs: array
- staffing_assumptions: array

Use realistic hourly rates:
- Project Manager: $150-200
- Solution Architect: $175-225
- Technical Lead: $150-200
- Senior Developer: $125-175
- Developer: $90-130
- QA Engineer: $85-120
- DevOps Engineer: $120-160
- UI/UX Designer: $100-150
- Business Analyst: $100-140

Typical team structure balances seniority levels."""

        user_prompt = f"""Total Effort Hours: {metrics.total_effort_hours}
With Contingency: {metrics.total_with_contingency}
Effort by Phase: {json.dumps(metrics.effort_breakdown.by_phase, default=str)}
Effort by Role: {json.dumps(metrics.effort_breakdown.by_role)}

Create detailed staffing plan with roles, allocations, and timeline."""

        return system_prompt, user_prompt

    def _parse_response(self, raw_response: str) -> dict[str, Any]:
        """Parse LLM response."""
        parsed = extract_json_from_text(raw_response)
        if parsed is None:
            raise ValueError("Could not parse JSON from response")
        return parsed

    def _update_state(
        self, state: ProjectEstimationState, data: dict[str, Any]
    ) -> ProjectEstimationState:
        """Update state with staffing plan."""
        # Parse role allocations
        role_allocations = []
        for r in data.get("role_allocations", []):
            allocation = RoleAllocation(
                role=RoleType(r["role"]),
                count=r["count"],
                effort_hours=r["effort_hours"],
                hourly_rate=r.get("hourly_rate", 100.0),
                allocation_percentage=r.get("allocation_percentage", 100.0),
                start_phase=ProjectPhase(r["start_phase"]),
                end_phase=ProjectPhase(r["end_phase"]),
                responsibilities=r.get("responsibilities", []),
            )
            allocation.calculate_cost()
            role_allocations.append(allocation)

        # Parse phase staffing
        phase_staffing = []
        for p in data.get("phase_staffing", []):
            phase_roles = [
                RoleAllocation(
                    role=RoleType(pr["role"]),
                    count=pr["count"],
                    effort_hours=pr["effort_hours"],
                    hourly_rate=pr.get("hourly_rate", 100.0),
                    allocation_percentage=pr.get("allocation_percentage", 100.0),
                    start_phase=ProjectPhase(p["phase"]),
                    end_phase=ProjectPhase(p["phase"]),
                    responsibilities=pr.get("responsibilities", []),
                )
                for pr in p.get("roles", [])
            ]
            for pr in phase_roles:
                pr.calculate_cost()
            
            phase = PhaseStaffing(
                phase=ProjectPhase(p["phase"]),
                duration_weeks=p["duration_weeks"],
                roles=phase_roles,
            )
            phase.calculate_totals()
            phase_staffing.append(phase)

        # Create staffing plan
        staffing_plan = StaffingPlan(
            role_allocations=role_allocations,
            phase_staffing=phase_staffing,
            total_project_duration_weeks=data.get("total_project_duration_weeks", 0),
            ramp_up_strategy=data.get("ramp_up_strategy", ""),
            ramp_down_strategy=data.get("ramp_down_strategy", ""),
            skills_required=data.get("skills_required", []),
            training_needs=data.get("training_needs", []),
            staffing_assumptions=data.get("staffing_assumptions", []),
        )

        staffing_plan.calculate_totals()

        state.staffing_plan = staffing_plan
        state.confidence_scores.staffing_plan = 0.80
        
        return state
