"""Domain enumerations for presales estimation."""

from enum import Enum


class ComplexityLevel(str, Enum):
    """Complexity level for features, epics, and technical components."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    VERY_HIGH = "very_high"


class ProjectType(str, Enum):
    """Type of presales project."""

    CUSTOM_SOFTWARE = "custom_software"
    SYSTEM_INTEGRATION = "system_integration"
    CLOUD_MIGRATION = "cloud_migration"
    MODERNIZATION = "modernization"
    DATA_PLATFORM = "data_platform"
    AI_ML_SOLUTION = "ai_ml_solution"
    MOBILE_APPLICATION = "mobile_application"
    WEB_APPLICATION = "web_application"


class ProjectPhase(str, Enum):
    """Software development lifecycle phase."""

    REQUIREMENTS = "requirements"
    DESIGN = "design"
    DEVELOPMENT = "development"
    TESTING = "testing"
    DEPLOYMENT = "deployment"
    SUPPORT = "support"


class RoleType(str, Enum):
    """Project role types."""

    PROJECT_MANAGER = "project_manager"
    SOLUTION_ARCHITECT = "solution_architect"
    TECHNICAL_LEAD = "technical_lead"
    SENIOR_DEVELOPER = "senior_developer"
    DEVELOPER = "developer"
    QA_ENGINEER = "qa_engineer"
    DEVOPS_ENGINEER = "devops_engineer"
    UI_UX_DESIGNER = "ui_ux_designer"
    BUSINESS_ANALYST = "business_analyst"
    DATA_ENGINEER = "data_engineer"
    ML_ENGINEER = "ml_engineer"


class RiskLevel(str, Enum):
    """Risk impact/probability level."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class IntegrationType(str, Enum):
    """Type of system integration."""

    REST_API = "rest_api"
    SOAP = "soap"
    MESSAGE_QUEUE = "message_queue"
    DATABASE = "database"
    FILE_TRANSFER = "file_transfer"
    EVENT_DRIVEN = "event_driven"
    WEBHOOK = "webhook"


class AzureServiceCategory(str, Enum):
    """Azure service categories."""

    COMPUTE = "compute"
    STORAGE = "storage"
    DATABASE = "database"
    NETWORKING = "networking"
    SECURITY = "security"
    AI_ML = "ai_ml"
    INTEGRATION = "integration"
    MONITORING = "monitoring"
    DEVOPS = "devops"
