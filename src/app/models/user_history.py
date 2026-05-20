from datetime import datetime
from typing import Optional

from sqlmodel import Field, SQLModel


class UserHistory(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    action_type: str = Field(index=True)
    prompt_context: str
    llm_response: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
