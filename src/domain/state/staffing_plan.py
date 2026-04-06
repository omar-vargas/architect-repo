"""Staffing plan domain models."""

from pydantic import BaseModel, Field

from src.domain.enums import ProjectPhase, RoleType


class RoleAllocation(BaseModel):
    """Resource allocation for a specific role."""

    role: RoleType = Field(..., description="Role type")
    count: int = Field(..., ge=1, description="Number of resources needed")
    effort_hours: float = Field(..., ge=0, description="Total effort hours for this role")
    hourly_rate: float = Field(0.0, ge=0, description="Estimated hourly rate")
    total_cost: float = Field(0.0, ge=0, description="Total cost for this role")
    allocation_percentage: float = Field(
        100.0, ge=0, le=100, description="% of time allocated to project"
    )
    start_phase: ProjectPhase = Field(..., description="Phase when role starts")
    end_phase: ProjectPhase = Field(..., description="Phase when role ends")
    responsibilities: list[str] = Field(
        default_factory=list, description="Key responsibilities"
    )

    def calculate_cost(self) -> None:
        """Calculate total cost based on hours and rate."""
        self.total_cost = self.effort_hours * self.hourly_rate


class PhaseStaffing(BaseModel):
    """Staffing requirements for a specific project phase."""

    phase: ProjectPhase = Field(..., description="Project phase")
    duration_weeks: int = Field(..., ge=1, description="Phase duration in weeks")
    roles: list[RoleAllocation] = Field(default_factory=list, description="Role allocations")
    total_fte: float = Field(0.0, ge=0, description="Total full-time equivalents")
    phase_cost: float = Field(0.0, ge=0, description="Total phase cost")

    def calculate_totals(self) -> None:
        """Calculate total FTE and cost for the phase."""
        self.phase_cost = sum(role.total_cost for role in self.roles)
        # FTE calculation: sum of (count * allocation_percentage/100) for each role
        self.total_fte = sum(role.count * (role.allocation_percentage / 100) for role in self.roles)


class StaffingPlan(BaseModel):
    """Complete staffing plan for the project."""

    role_allocations: list[RoleAllocation] = Field(
        default_factory=list, description="All role allocations"
    )
    phase_staffing: list[PhaseStaffing] = Field(
        default_factory=list, description="Staffing by phase"
    )
    total_project_duration_weeks: int = Field(0, ge=0, description="Total project duration")
    peak_team_size: int = Field(0, ge=0, description="Maximum team size at any point")
    average_team_size: float = Field(0.0, ge=0, description="Average team size")
    total_staff_cost: float = Field(0.0, ge=0, description="Total staffing cost")
    ramp_up_strategy: str = Field("", description="Team ramp-up strategy")
    ramp_down_strategy: str = Field("", description="Team ramp-down strategy")
    skills_required: list[str] = Field(
        default_factory=list, description="Key skills required for the team"
    )
    training_needs: list[str] = Field(
        default_factory=list, description="Identified training needs"
    )
    staffing_assumptions: list[str] = Field(
        default_factory=list, description="Key staffing assumptions"
    )

    def calculate_totals(self) -> None:
        """Calculate total staffing metrics."""
        self.total_staff_cost = sum(role.total_cost for role in self.role_allocations)
        
        # Calculate peak and average team size from phase staffing
        if self.phase_staffing:
            team_sizes = [
                sum(role.count for role in phase.roles) for phase in self.phase_staffing
            ]
            self.peak_team_size = max(team_sizes) if team_sizes else 0
            self.average_team_size = sum(team_sizes) / len(team_sizes) if team_sizes else 0.0

    def get_role_summary(self) -> dict[RoleType, dict[str, float]]:
        """Get summary of effort and cost by role."""
        summary: dict[RoleType, dict[str, float]] = {}
        for allocation in self.role_allocations:
            if allocation.role not in summary:
                summary[allocation.role] = {"count": 0, "hours": 0.0, "cost": 0.0}
            summary[allocation.role]["count"] += allocation.count
            summary[allocation.role]["hours"] += allocation.effort_hours
            summary[allocation.role]["cost"] += allocation.total_cost
        return summary

    class Config:
        """Pydantic configuration."""

        json_schema_extra = {
            "example": {
                "total_project_duration_weeks": 48,
                "peak_team_size": 12,
                "average_team_size": 8.5,
                "total_staff_cost": 1200000.0,
            }
        }
