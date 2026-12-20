import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DataSourceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    publisher: str
    source_url: str
    publication_period: str | None
    geographical_coverage: str | None
    update_frequency: str | None
    license: str | None
    status: str
    metadata_json: dict
    created_at: datetime
