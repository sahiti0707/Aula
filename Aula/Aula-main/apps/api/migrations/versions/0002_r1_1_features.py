"""R1.1: classrooms, AI summaries, completion rules, MFA, audit and usage.

Revision ID: 0002_r1_1_features
Revises: 0001_r1_core

All tenant-owned tables enable and force row-level security using the same
transaction-local `app.workspace_id` setting as R1. `audit_logs` is append-only
through a trigger, and `mfa_secrets` is scoped to the authenticated user.
"""

from alembic import op

revision = "0002_r1_1_features"
down_revision = "0001_r1_core"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        ALTER TABLE users ADD COLUMN is_platform_admin boolean NOT NULL DEFAULT false;

        CREATE TABLE groups (
            id uuid PRIMARY KEY,
            workspace_id uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
            name text NOT NULL,
            type text NOT NULL DEFAULT 'classroom',
            created_by uuid NOT NULL REFERENCES users(id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            UNIQUE (workspace_id, id)
        );

        CREATE TABLE group_memberships (
            id uuid PRIMARY KEY,
            workspace_id uuid NOT NULL,
            group_id uuid NOT NULL,
            user_id uuid NOT NULL REFERENCES users(id),
            role text NOT NULL DEFAULT 'member',
            joined_at timestamptz NOT NULL DEFAULT now(),
            UNIQUE (workspace_id, id),
            UNIQUE (group_id, user_id),
            FOREIGN KEY (workspace_id, group_id) REFERENCES groups(workspace_id, id) ON DELETE CASCADE,
            -- A classroom cannot contain a user from another workspace.
            FOREIGN KEY (workspace_id, user_id) REFERENCES memberships(workspace_id, user_id) ON DELETE CASCADE
        );

        CREATE TABLE ai_summaries (
            id uuid PRIMARY KEY,
            workspace_id uuid NOT NULL,
            course_id uuid NOT NULL,
            material_id uuid,
            lesson_id uuid,
            faculty_id uuid NOT NULL REFERENCES users(id),
            title text NOT NULL,
            content text NOT NULL,
            status text NOT NULL DEFAULT 'draft' CHECK (status IN ('draft','published')),
            created_at timestamptz NOT NULL DEFAULT now(),
            published_at timestamptz,
            UNIQUE (workspace_id, id),
            FOREIGN KEY (workspace_id, course_id) REFERENCES courses(workspace_id, id) ON DELETE CASCADE
        );

        CREATE TABLE course_completion_rules (
            id uuid PRIMARY KEY,
            workspace_id uuid NOT NULL,
            course_id uuid NOT NULL,
            min_progress_pct numeric(5,1) NOT NULL,
            require_all_lessons boolean NOT NULL DEFAULT true,
            require_all_assessments boolean NOT NULL DEFAULT false,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz,
            UNIQUE (workspace_id, course_id),
            FOREIGN KEY (workspace_id, course_id) REFERENCES courses(workspace_id, id) ON DELETE CASCADE
        );

        CREATE TABLE mfa_secrets (
            user_id uuid PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
            encrypted_secret text NOT NULL,
            encryption_key_id text NOT NULL,
            recovery_codes jsonb NOT NULL DEFAULT '[]'::jsonb,
            recovery_codes_used jsonb NOT NULL DEFAULT '[]'::jsonb,
            verified_at timestamptz,
            enabled_at timestamptz,
            created_at timestamptz NOT NULL DEFAULT now()
        );

        CREATE TABLE audit_logs (
            id uuid PRIMARY KEY,
            workspace_id uuid,
            user_id uuid NOT NULL REFERENCES users(id),
            action text NOT NULL,
            entity_type text NOT NULL,
            entity_id text,
            metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
            created_at timestamptz NOT NULL DEFAULT now()
        );

        CREATE OR REPLACE FUNCTION prevent_audit_mutation() RETURNS trigger AS $$
        BEGIN
            RAISE EXCEPTION 'audit_logs is append-only';
        END;
        $$ LANGUAGE plpgsql;

        CREATE TRIGGER audit_logs_no_update
            BEFORE UPDATE OR DELETE ON audit_logs
            FOR EACH ROW EXECUTE FUNCTION prevent_audit_mutation();

        CREATE TABLE usage_metrics (
            id text PRIMARY KEY,
            workspace_id uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
            metric_key text NOT NULL,
            metric_value numeric(12,2) NOT NULL,
            period_start timestamptz NOT NULL,
            period_end timestamptz NOT NULL,
            recorded_at timestamptz NOT NULL DEFAULT now(),
            UNIQUE (workspace_id, metric_key, period_start)
        );
        """
    )

    for index in [
        "CREATE INDEX ix_groups_workspace ON groups(workspace_id)",
        "CREATE INDEX ix_group_memberships_workspace_group ON group_memberships(workspace_id, group_id)",
        "CREATE INDEX ix_ai_summaries_workspace_course ON ai_summaries(workspace_id, course_id)",
        "CREATE INDEX ix_audit_logs_workspace_created ON audit_logs(workspace_id, created_at DESC)",
        "CREATE INDEX ix_usage_metrics_workspace_period ON usage_metrics(workspace_id, period_start)",
    ]:
        op.execute(index)

    op.execute(
        """
        DO $$
        DECLARE table_name text;
        BEGIN
            FOREACH table_name IN ARRAY ARRAY[
                'groups', 'group_memberships', 'ai_summaries',
                'course_completion_rules', 'usage_metrics'
            ]
            LOOP
                EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', table_name);
                EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', table_name);
                EXECUTE format(
                    'CREATE POLICY workspace_isolation ON %I USING (
                        workspace_id = NULLIF(current_setting(''app.workspace_id'', true), '''')::uuid
                    ) WITH CHECK (
                        workspace_id = NULLIF(current_setting(''app.workspace_id'', true), '''')::uuid
                    )', table_name
                );
            END LOOP;
        END $$;

        ALTER TABLE mfa_secrets ENABLE ROW LEVEL SECURITY;
        ALTER TABLE mfa_secrets FORCE ROW LEVEL SECURITY;
        CREATE POLICY mfa_user_isolation ON mfa_secrets USING (
            user_id = NULLIF(current_setting('app.user_id', true), '')::uuid
        ) WITH CHECK (
            user_id = NULLIF(current_setting('app.user_id', true), '')::uuid
        );

        -- audit_logs is readable within a workspace; platform-level rows
        -- (workspace_id IS NULL) are visible to the platform administration role.
        ALTER TABLE audit_logs ENABLE ROW LEVEL SECURITY;
        ALTER TABLE audit_logs FORCE ROW LEVEL SECURITY;
        CREATE POLICY audit_workspace_read ON audit_logs FOR SELECT USING (
            workspace_id = NULLIF(current_setting('app.workspace_id', true), '')::uuid
        );
        CREATE POLICY audit_append ON audit_logs FOR INSERT WITH CHECK (true);
        """
    )


def downgrade() -> None:
    op.execute(
        """
        DROP TRIGGER IF EXISTS audit_logs_no_update ON audit_logs;
        DROP FUNCTION IF EXISTS prevent_audit_mutation();
        DROP TABLE IF EXISTS usage_metrics CASCADE;
        DROP TABLE IF EXISTS audit_logs CASCADE;
        DROP TABLE IF EXISTS mfa_secrets CASCADE;
        DROP TABLE IF EXISTS course_completion_rules CASCADE;
        DROP TABLE IF EXISTS ai_summaries CASCADE;
        DROP TABLE IF EXISTS group_memberships CASCADE;
        DROP TABLE IF EXISTS groups CASCADE;
        ALTER TABLE users DROP COLUMN IF EXISTS is_platform_admin;
        """
    )
