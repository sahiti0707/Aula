"""Production features: announcements, discussions, TA assignments, onboarding, auth tokens.

Revision ID: 0003_production_features
Revises: 0002_r1_1_features

Tenant-owned tables enable and force row-level security using the same
transaction-local `app.workspace_id` setting as R1/R2 where applicable.
User-scoped tables (auth_tokens, onboarding_progress) use `app.user_id` policies.
"""

from alembic import op

revision = "0003_production_features"
down_revision = "0002_r1_1_features"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE auth_tokens (
            id uuid PRIMARY KEY,
            user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            workspace_id uuid REFERENCES workspaces(id) ON DELETE CASCADE,
            token_hash bytea NOT NULL,
            kind text NOT NULL DEFAULT 'session',
            created_at timestamptz NOT NULL DEFAULT now(),
            expires_at timestamptz NOT NULL,
            revoked_at timestamptz,
            metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
            UNIQUE (token_hash)
        );

        CREATE TABLE announcements (
            id uuid PRIMARY KEY,
            workspace_id uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
            course_id uuid,
            title text NOT NULL,
            body text NOT NULL,
            status text NOT NULL DEFAULT 'draft' CHECK (status IN ('draft', 'published')),
            pinned boolean NOT NULL DEFAULT false,
            author_id uuid NOT NULL REFERENCES users(id),
            created_at timestamptz NOT NULL DEFAULT now(),
            published_at timestamptz,
            UNIQUE (workspace_id, id)
        );

        CREATE TABLE discussion_threads (
            id uuid PRIMARY KEY,
            workspace_id uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
            course_id uuid NOT NULL,
            title text NOT NULL,
            body text NOT NULL,
            author_id uuid NOT NULL REFERENCES users(id),
            created_at timestamptz NOT NULL DEFAULT now(),
            locked boolean NOT NULL DEFAULT false,
            post_count integer NOT NULL DEFAULT 0 CHECK (post_count >= 0),
            UNIQUE (workspace_id, id)
        );

        CREATE TABLE discussion_posts (
            id uuid PRIMARY KEY,
            workspace_id uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
            thread_id uuid NOT NULL,
            author_id uuid NOT NULL REFERENCES users(id),
            body text NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now(),
            parent_post_id uuid,
            UNIQUE (workspace_id, id),
            FOREIGN KEY (workspace_id, thread_id) REFERENCES discussion_threads(workspace_id, id) ON DELETE CASCADE
        );

        CREATE TABLE ta_assignments (
            id uuid PRIMARY KEY,
            workspace_id uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
            user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            course_ids jsonb NOT NULL DEFAULT '[]'::jsonb,
            assigned_by uuid NOT NULL REFERENCES users(id),
            created_at timestamptz NOT NULL DEFAULT now(),
            UNIQUE (workspace_id, user_id),
            UNIQUE (workspace_id, id),
            FOREIGN KEY (workspace_id, user_id) REFERENCES memberships(workspace_id, user_id) ON DELETE CASCADE
        );

        CREATE TABLE onboarding_progress (
            user_id uuid PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
            workspace_id uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
            completed_steps jsonb NOT NULL DEFAULT '[]'::jsonb,
            updated_at timestamptz NOT NULL DEFAULT now()
        );
        """
    )

    for index in [
        "CREATE INDEX ix_auth_tokens_user ON auth_tokens(user_id)",
        "CREATE INDEX ix_auth_tokens_workspace ON auth_tokens(workspace_id)",
        "CREATE INDEX ix_auth_tokens_expires ON auth_tokens(expires_at)",
        "CREATE INDEX ix_announcements_workspace_created ON announcements(workspace_id, created_at DESC)",
        "CREATE INDEX ix_announcements_workspace_course ON announcements(workspace_id, course_id)",
        "CREATE INDEX ix_discussion_threads_workspace_course ON discussion_threads(workspace_id, course_id, created_at DESC)",
        "CREATE INDEX ix_discussion_posts_workspace_thread ON discussion_posts(workspace_id, thread_id, created_at)",
        "CREATE INDEX ix_ta_assignments_workspace_user ON ta_assignments(workspace_id, user_id)",
        "CREATE INDEX ix_onboarding_progress_workspace ON onboarding_progress(workspace_id)",
    ]:
        op.execute(index)

    op.execute(
        """
        DO $$
        DECLARE table_name text;
        BEGIN
            FOREACH table_name IN ARRAY ARRAY[
                'announcements', 'discussion_threads', 'discussion_posts', 'ta_assignments'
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

        -- auth_tokens: user-scoped; allow access when user matches OR workspace matches.
        ALTER TABLE auth_tokens ENABLE ROW LEVEL SECURITY;
        ALTER TABLE auth_tokens FORCE ROW LEVEL SECURITY;
        CREATE POLICY auth_tokens_user_or_workspace ON auth_tokens USING (
            user_id = NULLIF(current_setting('app.user_id', true), '')::uuid
            OR workspace_id = NULLIF(current_setting('app.workspace_id', true), '')::uuid
        ) WITH CHECK (
            user_id = NULLIF(current_setting('app.user_id', true), '')::uuid
            OR workspace_id = NULLIF(current_setting('app.workspace_id', true), '')::uuid
        );

        -- onboarding_progress: user-scoped; workspace_id also checked for tenant context.
        ALTER TABLE onboarding_progress ENABLE ROW LEVEL SECURITY;
        ALTER TABLE onboarding_progress FORCE ROW LEVEL SECURITY;
        CREATE POLICY onboarding_progress_user_or_workspace ON onboarding_progress USING (
            user_id = NULLIF(current_setting('app.user_id', true), '')::uuid
            OR workspace_id = NULLIF(current_setting('app.workspace_id', true), '')::uuid
        ) WITH CHECK (
            user_id = NULLIF(current_setting('app.user_id', true), '')::uuid
            OR workspace_id = NULLIF(current_setting('app.workspace_id', true), '')::uuid
        );
        """
    )


def downgrade() -> None:
    op.execute(
        """
        DROP TABLE IF EXISTS onboarding_progress CASCADE;
        DROP TABLE IF EXISTS ta_assignments CASCADE;
        DROP TABLE IF EXISTS discussion_posts CASCADE;
        DROP TABLE IF EXISTS discussion_threads CASCADE;
        DROP TABLE IF EXISTS announcements CASCADE;
        DROP TABLE IF EXISTS auth_tokens CASCADE;
        """
    )
