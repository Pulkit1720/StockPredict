"""User Groq interaction history for the history page."""

from __future__ import annotations

from typing import Any, Dict, List

import reflex as rx
from sqlalchemy import desc
from sqlmodel import Session, select

from app.models.db import engine, init_db
from app.models.user_history import UserHistory
from stock_predictor.states.auth_state import AuthState


class HistoryState(rx.State):
    history_items: List[Dict[str, Any]] = []
    loading: bool = False

    @rx.var(cache=True)
    def history_is_empty(self) -> bool:
        return len(self.history_items) == 0

    async def load_history(self):
        self.loading = True
        yield
        try:
            auth = await self.get_state(AuthState)
            user_id = auth.current_user_id
            if not user_id:
                self.history_items = []
                return
            init_db()
            with Session(engine) as session:
                stmt = (
                    select(UserHistory)
                    .where(UserHistory.user_id == user_id)
                    .order_by(desc(UserHistory.created_at))
                )
                rows = session.exec(stmt).all()
                self.history_items = [
                    {
                        "accordion_key": f"{h.id}-{h.created_at.isoformat()}",
                        "action_type": h.action_type,
                        "prompt_context": h.prompt_context[:500]
                        + ("..." if len(h.prompt_context) > 500 else ""),
                        "llm_response": h.llm_response,
                        "created_at": h.created_at.strftime("%Y-%m-%d %H:%M UTC"),
                    }
                    for h in rows
                ]
        finally:
            self.loading = False
