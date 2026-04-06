"""Cloud architecture domain models."""

from pydantic import BaseModel, Field

from src.domain.enums import AzureServiceCategory


class AzureService(BaseModel):
    """Azure service recommendation."""

    service_name: str = Field(..., description="Azure service name")
    category: AzureServiceCategory = Field(..., description="Service category")
    sku_tier: str = Field(..., description="Recommended SKU/tier (Basic, Standard, Premium, etc.)")
    description: str = Field(..., description="Service purpose in the solution")
    justification: str = Field(..., description="Why this service was chosen")
    estimated_monthly_cost: float = Field(
        0.0, ge=0, description="Estimated monthly cost in USD"
    )
    scaling_strategy: str = Field("", description="Scaling approach (manual, auto, etc.)")
    dependencies: list[str] = Field(
        default_factory=list, description="Dependencies on other services"
    )


class NetworkingConfig(BaseModel):
    """Networking and connectivity configuration."""

    vnet_required: bool = Field(False, description="Virtual network required")
    subnet_count: int = Field(0, ge=0, description="Number of subnets needed")
    private_endpoints: bool = Field(False, description="Private endpoints required")
    vpn_required: bool = Field(False, description="VPN connectivity required")
    cdn_required: bool = Field(False, description="CDN required")
    traffic_manager: bool = Field(False, description="Traffic Manager for geo-distribution")
    description: str = Field("", description="Networking architecture description")


class SecurityConfig(BaseModel):
    """Security and compliance configuration."""

    authentication_method: str = Field("", description="Authentication approach (AAD, B2C, etc.)")
    key_vault_required: bool = Field(True, description="Azure Key Vault required")
    managed_identity: bool = Field(True, description="Use managed identities")
    data_encryption: bool = Field(True, description="Data encryption at rest and in transit")
    compliance_standards: list[str] = Field(
        default_factory=list, description="Compliance standards to meet (HIPAA, GDPR, etc.)"
    )
    security_considerations: list[str] = Field(
        default_factory=list, description="Key security considerations"
    )


class MonitoringConfig(BaseModel):
    """Monitoring and observability configuration."""

    application_insights: bool = Field(True, description="Application Insights enabled")
    log_analytics: bool = Field(True, description="Log Analytics workspace")
    alerts_configured: bool = Field(True, description="Azure Monitor alerts")
    custom_dashboards: bool = Field(False, description="Custom monitoring dashboards")
    monitoring_strategy: str = Field("", description="Overall monitoring strategy")


class CloudArchitecture(BaseModel):
    """Complete cloud architecture design for Azure."""

    azure_services: list[AzureService] = Field(
        default_factory=list, description="Recommended Azure services"
    )
    networking: NetworkingConfig = Field(
        default_factory=NetworkingConfig, description="Networking configuration"
    )
    security: SecurityConfig = Field(
        default_factory=SecurityConfig, description="Security configuration"
    )
    monitoring: MonitoringConfig = Field(
        default_factory=MonitoringConfig, description="Monitoring configuration"
    )
    architecture_summary: str = Field("", description="High-level architecture summary")
    deployment_model: str = Field(
        "", description="Deployment model (single-region, multi-region, etc.)"
    )
    disaster_recovery: str = Field("", description="DR and backup strategy")
    estimated_total_monthly_cost: float = Field(
        0.0, ge=0, description="Total estimated monthly Azure cost"
    )
    cost_optimization_opportunities: list[str] = Field(
        default_factory=list, description="Identified cost optimization opportunities"
    )
    scalability_approach: str = Field("", description="Overall scalability approach")

    def calculate_total_cost(self) -> None:
        """Calculate total monthly cost from all services."""
        self.estimated_total_monthly_cost = sum(
            service.estimated_monthly_cost for service in self.azure_services
        )

    class Config:
        """Pydantic configuration."""

        json_schema_extra = {
            "example": {
                "architecture_summary": "Multi-tier architecture with App Service, SQL Database, and Redis Cache",
                "deployment_model": "Single-region with zone redundancy",
                "estimated_total_monthly_cost": 3500.0,
            }
        }
