"""Data Transfer Objects for estimation requests."""

from typing import Any, Optional

from pydantic import BaseModel, Field


class EstimationRequest(BaseModel):
    """Input request for creating a new estimation."""

    project_query: str = Field(
        ..., description="Search query to find project information", min_length=1
    )
    estimation_id: Optional[str] = Field(
        None, description="Optional estimation ID (will be generated if not provided)"
    )
    

    class Config:
        """Pydantic configuration."""

        json_schema_extra = {
            "example": {
                "project_query": "Healthcare portal modernization project",
                "estimation_id": "EST-2024-001",
            }
        }


class EstimationResponse(BaseModel):
    """Output response containing estimation results."""

    estimation_id: str = Field(..., description="Unique estimation identifier")
    completion_percentage: float = Field(..., ge=0, le=100, description="Completion percentage")
    overall_confidence: float = Field(..., ge=0, le=1, description="Overall confidence score")
    excel_variables: dict[str, Any] = Field(
        default_factory=dict, description="Variables for Excel population"
    )
    missing_sections: list[str] = Field(
        default_factory=list, description="List of incomplete sections"
    )
    success: bool = Field(..., description="Whether estimation completed successfully")
    error_message: Optional[str] = Field(None, description="Error message if failed")

    class Config:
        """Pydantic configuration."""

        json_schema_extra = {
            "example": {
                "estimation_id": "EST-2024-001",
                "completion_percentage": 100.0,
                "overall_confidence": 0.82,
                "success": True,
            }
        }
