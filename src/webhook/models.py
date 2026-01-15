"""Pydantic models for Microsoft Graph webhook notifications."""

from pydantic import BaseModel, Field
from typing import Optional, List, Any
from datetime import datetime
from enum import Enum


class LifecycleEventType(str, Enum):
    """Lifecycle event types for subscription management."""
    SUBSCRIPTION_REMOVED = "subscriptionRemoved"
    REAUTHORIZATION_REQUIRED = "reauthorizationRequired"
    MISSED = "missed"


class ResourceData(BaseModel):
    """Resource data included in the notification payload."""
    id: str = ""
    odata_id: Optional[str] = Field(None, alias="@odata.id")
    odata_type: Optional[str] = Field(None, alias="@odata.type")

    class Config:
        populate_by_name = True


class NotificationPayload(BaseModel):
    """Single notification payload from Microsoft Graph."""
    subscription_id: str = Field(..., alias="subscriptionId")
    subscription_expiration: Optional[datetime] = Field(
        None, alias="subscriptionExpirationDateTime"
    )
    change_type: str = Field(..., alias="changeType")
    resource: str
    resource_data: Optional[ResourceData] = Field(None, alias="resourceData")
    client_state: Optional[str] = Field(None, alias="clientState")
    tenant_id: Optional[str] = Field(None, alias="tenantId")
    lifecycle_event: Optional[LifecycleEventType] = Field(None, alias="lifecycleEvent")

    class Config:
        populate_by_name = True


class GraphNotification(BaseModel):
    """Wrapper for notification array from Microsoft Graph."""
    value: List[NotificationPayload]


class EncryptedContent(BaseModel):
    """Encrypted content in rich notifications."""
    data: Optional[str] = None
    data_signature: Optional[str] = Field(None, alias="dataSignature")
    data_key: Optional[str] = Field(None, alias="dataKey")
    encryption_certificate_id: Optional[str] = Field(None, alias="encryptionCertificateId")
    encryption_certificate_thumbprint: Optional[str] = Field(
        None, alias="encryptionCertificateThumbprint"
    )

    class Config:
        populate_by_name = True
