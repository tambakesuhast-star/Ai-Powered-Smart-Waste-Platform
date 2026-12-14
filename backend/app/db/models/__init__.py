from app.db.models.user import User, UserRole, UserProfile, UserPreference
from app.db.models.waste import (
    WasteCategory,
    SegregationRule,
    WasteScan,
    WasteScanItem,
    WasteClassificationFeedback,
)
from app.db.models.collection import (
    CollectionSlot,
    Collector,
    CollectionRequest,
    CollectionItem,
    CollectionAssignment,
    CollectionStatusHistory,
)
from app.db.models.recycling import (
    RecyclingFacility,
    FacilityWasteCategory,
    FacilityVerification,
    RecyclerProfile,
    MaterialListing,
    MarketplaceOffer,
    MarketplaceTransaction,
)
from app.db.models.reporting import WasteReport, ReportImage, ReportStatusHistory
from app.db.models.community import (
    Campaign,
    Event,
    EventRegistration,
    CommunityPost,
    CommunityReport,
)
from app.db.models.education import EducationalArticle, Quiz, QuizQuestion, QuizAttempt
from app.db.models.ai import (
    AIChatSession,
    AIChatMessage,
    AIFeedback,
    KnowledgeDocument,
    KnowledgeChunk,
)
from app.db.models.business import (
    Organization,
    OrganizationLocation,
    WasteRecord,
    WasteReportMonthly,
)
from app.db.models.system import (
    Notification,
    NotificationPreference,
    AuditLog,
    ApplicationSetting,
)

__all__ = [
    "User", "UserRole", "UserProfile", "UserPreference",
    "WasteCategory", "SegregationRule", "WasteScan", "WasteScanItem", "WasteClassificationFeedback",
    "CollectionSlot", "Collector", "CollectionRequest", "CollectionItem", "CollectionAssignment", "CollectionStatusHistory",
    "RecyclingFacility", "FacilityWasteCategory", "FacilityVerification", "RecyclerProfile",
    "MaterialListing", "MarketplaceOffer", "MarketplaceTransaction",
    "WasteReport", "ReportImage", "ReportStatusHistory",
    "Campaign", "Event", "EventRegistration", "CommunityPost", "CommunityReport",
    "EducationalArticle", "Quiz", "QuizQuestion", "QuizAttempt",
    "AIChatSession", "AIChatMessage", "AIFeedback", "KnowledgeDocument", "KnowledgeChunk",
    "Organization", "OrganizationLocation", "WasteRecord", "WasteReportMonthly",
    "Notification", "NotificationPreference", "AuditLog", "ApplicationSetting",
]
