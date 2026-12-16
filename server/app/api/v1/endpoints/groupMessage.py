from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
    WebSocket,
    WebSocketDisconnect,
    Query,
)
from sqlalchemy.orm import Session, joinedload
from app.config.db import get_db, SessionLocal
from app.models.auth import User, userRole
from app.models.groupMessage import GroupMessage
from app.models.teacherInsight import TeacherInsight
from app.schemas.groupMessage import (
    GroupMessageListResponse,
    GroupListResponse,
    SendMessageRequest,
    GroupMessageResponse,
)
from app.dependencies.dependencies import get_current_user
from app.utils.jwt_oauth import decode_oauth_access_token
from typing import Optional, List
import asyncio
import inspect
import json
from datetime import datetime

router = APIRouter()


from app.utils.socket_manager import manager


# --- Helper for WS Auth ---
async def get_current_user_ws(
    websocket: WebSocket,
    token: Optional[str],
    db: Session,
) -> Optional[User]:
    # 1. Try Query Param (Mobile often uses this)
    if not token:
        token = websocket.query_params.get("token")

    # 2. Try Authorization Header (if client supports custom headers in WS handshake)
    if not token:
        auth_header = websocket.headers.get("Authorization")
        if auth_header:
            scheme, _, param = auth_header.partition(" ")
            if scheme.lower() == "bearer":
                token = param

    # 3. Try Cookie (Browser)
    if not token:
        token = websocket.cookies.get("access_token")

    if not token:
        return None

    try:
        payload = decode_oauth_access_token(token)
        sub = payload.get("sub")
        if not sub:
            return None
        user = db.query(User).filter(User.id == sub).first()
        if not user:
            user = db.query(User).filter(User.email == sub).first()
        return user
    except Exception:
        return None



# --------------------------


@router.get("/", response_model=GroupListResponse)
def get_groups(
    db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
):
    groups = []

    if current_user.role == userRole.TEACHER:
        # Teacher: View their own group
        teacher_group = (
            db.query(TeacherInsight)
            .options(joinedload(TeacherInsight.owner))
            .filter(TeacherInsight.user_id == current_user.id)
            .first()
        )
        if teacher_group:
            groups.append(teacher_group)

    elif current_user.role == userRole.STUDENT:
        # Student: View all joined groups
        # We need to explicitly query to use joinedload if we want details efficiently
        # Alternatively, lazy loading works if session is active, but joinedload is better performance
        group_ids = [g.id for g in current_user.groups]
        if group_ids:
            groups = (
                db.query(TeacherInsight)
                .options(joinedload(TeacherInsight.owner))
                .filter(TeacherInsight.id.in_(group_ids))
                .all()
            )

    return {"groups": groups}


@router.get("/{group_id}", response_model=GroupMessageListResponse)
def get_messages_by_group(
    group_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Authorization Check
    if current_user.role == userRole.TEACHER:
        # Teacher: Must own the group
        teacher_group = (
            db.query(TeacherInsight)
            .filter(
                TeacherInsight.id == group_id,
                TeacherInsight.user_id == current_user.id,
            )
            .first()
        )
        if not teacher_group:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only view messages from your own group",
            )

    elif current_user.role == userRole.STUDENT:
        # Student: Must be a member
        is_member = any(group.id == group_id for group in current_user.groups)
        if not is_member:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not a member of this group",
            )

    # Fetch messages with sender details
    messages = (
        db.query(GroupMessage)
        .options(joinedload(GroupMessage.sender))
        .filter(GroupMessage.group_id == group_id)
        .order_by(GroupMessage.created_at.asc())
        .all()
    )

    return {"messages": messages}


@router.post("/", response_model=GroupMessageResponse)
async def send_message(
    request: SendMessageRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    target_group_id = request.group_id

    # Verify strict role-based access to groups
    if current_user.role == userRole.TEACHER:
        # Teacher: Find their own group
        teacher_group = (
            db.query(TeacherInsight)
            .filter(
                TeacherInsight.user_id == current_user.id,
            )
            .first()
        )
        if not teacher_group:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Teacher group not found",
            )

        # Auto-set group_id if not provided
        if not target_group_id:
            target_group_id = teacher_group.id

        # Verify matches own group
        if target_group_id != teacher_group.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only send messages to your own group",
            )

    elif current_user.role == userRole.STUDENT:
        if not target_group_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Group ID is required for students",
            )

        # Student can only send to joined groups
        is_member = any(group.id == target_group_id for group in current_user.groups)
        if not is_member:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not a member of this group",
            )

    # Create the message
    new_message = GroupMessage(
        group_id=target_group_id,
        sender_id=current_user.id,
        message=request.message,
    )
    db.add(new_message)
    db.commit()
    db.refresh(new_message)

    # Broadcast via WebSocket (Hybrid Approach)
    # We construct the response manually to match the schema
    # Pydantic model dump is useful here

    # We need to manually load or fetch sender because refresh deals with scalars primarily unless eager loaded
    # But usually 'sender' is not loaded by default.
    # Let's eager load it to be sure for the broadcast
    message_with_sender = (
        db.query(GroupMessage)
        .options(joinedload(GroupMessage.sender))
        .filter(GroupMessage.id == new_message.id)
        .first()
    )

    if message_with_sender:
        # Serialize using Pydantic
        response_data = GroupMessageResponse.model_validate(
            message_with_sender
        ).model_dump(mode="json")
        await manager.broadcast(response_data, target_group_id)

    return new_message


@router.websocket("/ws/{group_id}")
async def websocket_endpoint(
    websocket: WebSocket,
    group_id: str,
    token: Optional[str] = Query(None),
):
    # Authenticate and authorize before releasing the database connection.
    is_authorized = False
    with SessionLocal() as db:
        user = await get_current_user_ws(websocket, token, db)
        user_id = user.id if user else None
        if user and user.role == userRole.TEACHER:
            teacher_group = (
                db.query(TeacherInsight)
                .filter(TeacherInsight.user_id == user_id, TeacherInsight.id == group_id)
                .first()
            )
            is_authorized = teacher_group is not None
        elif user and user.role == userRole.STUDENT:
            is_authorized = any(g.id == group_id for g in user.groups)

    if not is_authorized:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    # 3. Connect
    await manager.connect(websocket, group_id)

    try:
        while True:
            # 4. Listen for messages (if client sends via WS)
            data = await websocket.receive_text()
            message_data = json.loads(data)
            content = message_data.get("message")

            if content:
                # Save to DB and close session immediately before broadcasting
                with SessionLocal() as db:
                    new_msg = GroupMessage(
                        group_id=group_id, sender_id=user_id, message=content
                    )
                    db.add(new_msg)
                    db.commit()
                    db.refresh(new_msg)

                    msg_with_sender = (
                        db.query(GroupMessage)
                        .options(joinedload(GroupMessage.sender))
                        .filter(GroupMessage.id == new_msg.id)
                        .first()
                    )

                    response_data = (
                        GroupMessageResponse.model_validate(msg_with_sender).model_dump(mode="json")
                        if msg_with_sender else None
                    )

                if response_data:
                    await manager.broadcast(response_data, group_id)

    except WebSocketDisconnect:
        res = manager.disconnect(websocket, group_id)
        if inspect.isawaitable(res):
            await res
    except Exception:
        res = manager.disconnect(websocket, group_id)
        if inspect.isawaitable(res):
            await res
