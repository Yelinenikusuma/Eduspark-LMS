import asyncio
from datetime import datetime
from sqlalchemy.orm import Session
from app.models.auth import Role, User
from app.models.platform import Notification
from app.websocket.manager import ws_manager


def _schedule_ws_push(user_id: int, payload: dict) -> None:
    try:
        loop = asyncio.get_running_loop()
        loop.create_task(ws_manager.send_to_user(user_id, payload))
    except RuntimeError:
        # Running outside an async loop (e.g., sync seed script)
        pass


def create_notification(
    db: Session,
    *,
    user_id: int,
    title: str,
    message: str,
    category: str = "general",
    link_url: str | None = None,
) -> Notification:
    notif = Notification(
        user_id=user_id,
        title=title,
        message=message,
        category=category,
        link_url=link_url,
        is_read=False,
    )
    db.add(notif)
    db.flush()
    _schedule_ws_push(
        user_id,
        {
            "type": "notification",
            "data": {
                "id": notif.id,
                "title": notif.title,
                "message": notif.message,
                "category": notif.category,
                "link_url": notif.link_url,
                "is_read": False,
                "created_at": (notif.created_at or datetime.utcnow()).isoformat(),
            },
        },
    )
    return notif


def notify_admins(
    db: Session,
    *,
    title: str,
    message: str,
    category: str = "admin",
    link_url: str | None = None,
) -> list[Notification]:
    admin_role = db.query(Role).filter(Role.name == "super_admin").first()
    if not admin_role:
        return []
    admins = (
        db.query(User)
        .filter(User.role_id == admin_role.id, User.is_active == True)  # noqa: E712
        .all()
    )
    return [
        create_notification(
            db,
            user_id=a.id,
            title=title,
            message=message,
            category=category,
            link_url=link_url,
        )
        for a in admins
    ]


def notify_users(
    db: Session,
    *,
    user_ids: list[int],
    title: str,
    message: str,
    category: str = "general",
    link_url: str | None = None,
) -> list[Notification]:
    return [
        create_notification(
            db,
            user_id=uid,
            title=title,
            message=message,
            category=category,
            link_url=link_url,
        )
        for uid in set(user_ids)
    ]
