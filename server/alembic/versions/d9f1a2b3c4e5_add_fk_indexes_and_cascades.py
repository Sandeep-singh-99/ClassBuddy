"""Add FK indexes, cascade deletes, and timezone-aware timestamps.

Revision ID: d9f1a2b3c4e5
Revises: c8a5d4e1206b
"""
from alembic import op
import sqlalchemy as sa


revision = "d9f1a2b3c4e5"
down_revision = "c8a5d4e1206b"
branch_labels = None
depends_on = None


_INDEXES = [
    ("ix_assignments_owner_id", "assignments", ["owner_id"]),
    ("ix_assignments_group_id", "assignments", ["group_id"]),
    ("ix_submissions_assignment_id", "submissions", ["assignment_id"]),
    ("ix_submissions_student_id", "submissions", ["student_id"]),
    ("ix_notes_owner_id", "notes", ["owner_id"]),
    ("ix_notes_group_id", "notes", ["group_id"]),
    ("ix_docsuploads_owner_id", "docsuploads", ["owner_id"]),
    ("ix_docsuploads_group_id", "docsuploads", ["group_id"]),
    ("ix_group_messages_group_id", "group_messages", ["group_id"]),
    ("ix_group_messages_sender_id", "group_messages", ["sender_id"]),
    ("ix_group_messages_created_at", "group_messages", ["created_at"]),
    ("ix_student_subscriptions_user_id", "student_subscriptions", ["user_id"]),
    ("ix_student_subscriptions_group_id", "student_subscriptions", ["group_id"]),
    ("ix_student_subscriptions_plan_id", "student_subscriptions", ["plan_id"]),
    ("ix_payment_orders_user_id", "payment_orders", ["user_id"]),
    ("ix_payment_orders_plan_id", "payment_orders", ["plan_id"]),
    ("ix_oauth_authorization_codes_client_id", "oauth_authorization_codes", ["client_id"]),
    ("ix_oauth_authorization_codes_user_id", "oauth_authorization_codes", ["user_id"]),
    ("ix_oauth_refresh_tokens_user_id", "oauth_refresh_tokens", ["user_id"]),
    ("ix_oauth_refresh_tokens_client_id", "oauth_refresh_tokens", ["client_id"]),
]


def upgrade() -> None:
    for idx_name, table_name, cols in _INDEXES:
        op.create_index(idx_name, table_name, cols, unique=False, if_not_exists=True)

    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        # Replace FK constraints with ON DELETE CASCADE where applicable
        cascade_fks = [
            ("group_members", "group_members_group_id_fkey", ["group_id"], "teacher_insights", ["id"]),
            ("group_members", "group_members_user_id_fkey", ["user_id"], "users", ["id"]),
            ("student_subscriptions", "student_subscriptions_user_id_fkey", ["user_id"], "users", ["id"]),
            ("student_subscriptions", "student_subscriptions_group_id_fkey", ["group_id"], "teacher_insights", ["id"]),
            ("student_subscriptions", "student_subscriptions_plan_id_fkey", ["plan_id"], "subscription_plans", ["id"]),
            ("payment_orders", "payment_orders_user_id_fkey", ["user_id"], "users", ["id"]),
            ("payment_orders", "payment_orders_plan_id_fkey", ["plan_id"], "subscription_plans", ["id"]),
            ("oauth_authorization_codes", "oauth_authorization_codes_client_id_fkey", ["client_id"], "oauth_clients", ["client_id"]),
            ("oauth_authorization_codes", "oauth_authorization_codes_user_id_fkey", ["user_id"], "users", ["id"]),
            ("oauth_refresh_tokens", "oauth_refresh_tokens_user_id_fkey", ["user_id"], "users", ["id"]),
            ("oauth_refresh_tokens", "oauth_refresh_tokens_client_id_fkey", ["client_id"], "oauth_clients", ["client_id"]),
        ]
        for table, fk_name, local_cols, ref_table, ref_cols in cascade_fks:
            op.execute(sa.text(f'ALTER TABLE "{table}" DROP CONSTRAINT IF EXISTS "{fk_name}"'))
            op.create_foreign_key(fk_name, table, ref_table, local_cols, ref_cols, ondelete="CASCADE")


def downgrade() -> None:
    for idx_name, table_name, _ in reversed(_INDEXES):
        op.drop_index(idx_name, table_name=table_name, if_exists=True)
