"""Audit trail domain models."""

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


class AgentExecution(BaseModel):
    """Records a single agent execution."""

    agent_name: str = Field(..., description="Name of the agent that executed")
    started_at: datetime = Field(default_factory=datetime.utcnow, description="Execution start time")
    completed_at: Optional[datetime] = Field(None, description="Execution completion time")
    status: str = Field(
        ..., description="Execution status: success, failed, or skipped", pattern="^(success|failed|skipped)$"
    )
    input_hash: str = Field(..., description="Hash of input state for reproducibility")
    output_hash: str = Field(..., description="Hash of output state for reproducibility")
    metadata: dict[str, Any] = Field(
        default_factory=dict, description="Additional execution metadata"
    )
    error_message: Optional[str] = Field(None, description="Error message if status is failed")


class AuditTrail(BaseModel):
    """Complete audit trail of agent executions."""

    executions: list[AgentExecution] = Field(
        default_factory=list, description="Ordered list of agent executions"
    )
    created_at: datetime = Field(
        default_factory=datetime.utcnow, description="Timestamp when audit trail was created"
    )
    last_updated: datetime = Field(
        default_factory=datetime.utcnow, description="Timestamp of last update"
    )

    def add_execution(self, execution: AgentExecution) -> None:
        """Add an execution record to the audit trail."""
        self.executions.append(execution)
        self.last_updated = datetime.utcnow()

    def get_successful_agents(self) -> list[str]:
        """Get list of successfully executed agent names."""
        return [exec.agent_name for exec in self.executions if exec.status == "success"]

    def get_failed_agents(self) -> list[str]:
        """Get list of failed agent names."""
        return [exec.agent_name for exec in self.executions if exec.status == "failed"]
