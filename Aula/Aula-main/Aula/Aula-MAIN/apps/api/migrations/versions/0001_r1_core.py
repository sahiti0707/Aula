"""R1 core LMS schema with transaction-local tenant RLS.

Revision ID: 0001_r1_core
Revises:
"""

from alembic import op

revision = "0001_r1_core"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS citext")
    op.execute(
        """
        CREATE TABLE users (
            id uuid PRIMARY KEY,
            email citext NOT NULL UNIQUE,
            password_hash text,
            full_name text NOT NULL,
            status text NOT NULL DEFAULT 'active' CHECK (status IN ('active','suspended','deleted')),
            locale text NOT NULL DEFAULT 'en',
            timezone text NOT NULL DEFAULT 'Asia/Kolkata',
            email_verified_at timestamptz,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now()
        );
        CREATE TABLE sessions (
            id uuid PRIMARY KEY,
            user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            token_hash bytea NOT NULL UNIQUE,
            created_at timestamptz NOT NULL,
            last_seen_at timestamptz NOT NULL,
            expires_at timestamptz NOT NULL,
            revoked_at timestamptz
        );
        CREATE TABLE workspaces (
            id uuid PRIMARY KEY,
            type text NOT NULL CHECK (type IN ('organization','solo')),
            name text NOT NULL,
            slug citext NOT NULL UNIQUE,
            status text NOT NULL CHECK (status IN ('active','suspended','closed')),
            owner_user_id uuid NOT NULL REFERENCES users(id),
            timezone text NOT NULL DEFAULT 'Asia/Kolkata',
            settings jsonb NOT NULL DEFAULT '{}'::jsonb,
            branding jsonb NOT NULL DEFAULT '{}'::jsonb,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now()
        );
        CREATE TABLE roles (
            id uuid PRIMARY KEY,
            workspace_id uuid REFERENCES workspaces(id) ON DELETE CASCADE,
            key text NOT NULL,
            name text NOT NULL,
            is_system boolean NOT NULL DEFAULT true,
            UNIQUE (workspace_id, key)
        );
        CREATE TABLE role_permissions (
            role_id uuid NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
            permission_key text NOT NULL,
            PRIMARY KEY (role_id, permission_key)
        );
        CREATE TABLE memberships (
            id uuid PRIMARY KEY,
            workspace_id uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
            user_id uuid NOT NULL REFERENCES users(id),
            role_id uuid NOT NULL REFERENCES roles(id),
            status text NOT NULL CHECK (status IN ('invited','pending_approval','active','suspended','removed')),
            external_id text,
            joined_at timestamptz,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            UNIQUE (workspace_id, user_id),
            UNIQUE (workspace_id, id)
        );
        CREATE TABLE invitations (
            id uuid PRIMARY KEY,
            workspace_id uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
            email citext NOT NULL,
            role_id uuid NOT NULL REFERENCES roles(id),
            status text NOT NULL CHECK (status IN ('pending','accepted','revoked','expired')),
            token_hash bytea UNIQUE,
            expires_at timestamptz NOT NULL,
            invited_by uuid NOT NULL REFERENCES users(id),
            accepted_at timestamptz
        );

        CREATE TABLE features (
            key text PRIMARY KEY,
            kind text NOT NULL CHECK (kind IN ('boolean','limit','enum','set')),
            unit text,
            description text NOT NULL DEFAULT '',
            default_value jsonb NOT NULL,
            is_active boolean NOT NULL DEFAULT true
        );
        CREATE TABLE plans (
            id uuid PRIMARY KEY,
            code text NOT NULL UNIQUE,
            name text NOT NULL,
            audience text NOT NULL CHECK (audience IN ('organization','solo','internal')),
            status text NOT NULL,
            metadata jsonb NOT NULL DEFAULT '{}'::jsonb
        );
        CREATE TABLE plan_entitlements (
            plan_id uuid NOT NULL REFERENCES plans(id) ON DELETE CASCADE,
            feature_key text NOT NULL REFERENCES features(key),
            value jsonb NOT NULL,
            PRIMARY KEY (plan_id, feature_key)
        );
        CREATE TABLE workspace_subscriptions (
            id uuid PRIMARY KEY,
            workspace_id uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
            plan_id uuid NOT NULL REFERENCES plans(id),
            status text NOT NULL
        );
        CREATE TABLE usage_counters (
            id uuid PRIMARY KEY,
            workspace_id uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
            feature_key text NOT NULL,
            used numeric(12,2) NOT NULL DEFAULT 0,
            reserved numeric(12,2) NOT NULL DEFAULT 0
        );

        CREATE TABLE courses (
            id uuid PRIMARY KEY,
            workspace_id uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
            title text NOT NULL,
            slug text NOT NULL,
            summary text NOT NULL DEFAULT '',
            status text NOT NULL CHECK (status IN ('draft','published','archived')),
            visibility text NOT NULL CHECK (visibility IN ('assigned','join_code','workspace_open','public')),
            owner_user_id uuid NOT NULL REFERENCES users(id),
            start_at timestamptz,
            end_at timestamptz,
            settings jsonb NOT NULL DEFAULT '{}'::jsonb,
            deleted_at timestamptz,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            UNIQUE (workspace_id, id),
            UNIQUE (workspace_id, slug)
        );
        CREATE TABLE modules (
            id uuid PRIMARY KEY,
            workspace_id uuid NOT NULL,
            course_id uuid NOT NULL,
            title text NOT NULL,
            position integer NOT NULL,
            status text NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            UNIQUE (workspace_id, id),
            FOREIGN KEY (workspace_id, course_id) REFERENCES courses(workspace_id, id) ON DELETE CASCADE
        );
        CREATE TABLE lessons (
            id uuid PRIMARY KEY,
            workspace_id uuid NOT NULL,
            course_id uuid NOT NULL,
            module_id uuid NOT NULL,
            title text NOT NULL,
            type text NOT NULL CHECK (type IN ('text','video','file','link','meeting','assessment')),
            content jsonb NOT NULL DEFAULT '{}'::jsonb,
            position integer NOT NULL,
            is_required boolean NOT NULL DEFAULT true,
            status text NOT NULL,
            duration_min integer,
            assessment_id uuid,
            deleted_at timestamptz,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            UNIQUE (workspace_id, id),
            FOREIGN KEY (workspace_id, course_id) REFERENCES courses(workspace_id, id) ON DELETE CASCADE,
            FOREIGN KEY (workspace_id, module_id) REFERENCES modules(workspace_id, id) ON DELETE CASCADE
        );
        CREATE TABLE live_sessions (
            id uuid PRIMARY KEY,
            workspace_id uuid NOT NULL,
            course_id uuid NOT NULL,
            lesson_id uuid,
            title text NOT NULL,
            provider text NOT NULL,
            join_url text NOT NULL CHECK (join_url LIKE 'https://%'),
            starts_at timestamptz NOT NULL,
            ends_at timestamptz,
            visible_from timestamptz,
            status text NOT NULL,
            FOREIGN KEY (workspace_id, course_id) REFERENCES courses(workspace_id, id) ON DELETE CASCADE
        );
        CREATE TABLE enrollments (
            id uuid PRIMARY KEY,
            workspace_id uuid NOT NULL,
            course_id uuid NOT NULL,
            user_id uuid NOT NULL REFERENCES users(id),
            status text NOT NULL CHECK (status IN ('active','completed','dropped','suspended')),
            enrolled_at timestamptz NOT NULL,
            completed_at timestamptz,
            UNIQUE (course_id, user_id),
            UNIQUE (workspace_id, id),
            FOREIGN KEY (workspace_id, course_id) REFERENCES courses(workspace_id, id) ON DELETE CASCADE
        );
        CREATE TABLE access_grants (
            id uuid PRIMARY KEY,
            workspace_id uuid NOT NULL,
            course_id uuid NOT NULL,
            user_id uuid NOT NULL,
            enrollment_id uuid,
            source_type text NOT NULL CHECK (source_type IN ('assignment','join_code','admin_grant','free','purchase','subscription')),
            status text NOT NULL CHECK (status IN ('active','revoked','expired')),
            starts_at timestamptz NOT NULL,
            expires_at timestamptz,
            revoked_at timestamptz,
            revoked_reason text,
            FOREIGN KEY (workspace_id, course_id) REFERENCES courses(workspace_id, id) ON DELETE CASCADE,
            FOREIGN KEY (workspace_id, enrollment_id) REFERENCES enrollments(workspace_id, id) ON DELETE RESTRICT
        );
        CREATE TABLE lesson_progress (
            id uuid PRIMARY KEY,
            workspace_id uuid NOT NULL,
            enrollment_id uuid NOT NULL,
            user_id uuid NOT NULL,
            course_id uuid NOT NULL,
            lesson_id uuid NOT NULL,
            status text NOT NULL CHECK (status IN ('not_started','in_progress','completed')),
            completed_at timestamptz,
            last_viewed_at timestamptz NOT NULL,
            time_spent_sec integer NOT NULL DEFAULT 0 CHECK (time_spent_sec >= 0),
            UNIQUE (user_id, lesson_id),
            FOREIGN KEY (workspace_id, lesson_id) REFERENCES lessons(workspace_id, id) ON DELETE CASCADE,
            FOREIGN KEY (workspace_id, enrollment_id) REFERENCES enrollments(workspace_id, id) ON DELETE CASCADE
        );

        CREATE TABLE questions (
            id uuid PRIMARY KEY,
            workspace_id uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
            course_id uuid,
            type text NOT NULL CHECK (type IN ('mcq','multi_select','true_false','short_answer','long_answer','coding','file_upload')),
            body jsonb NOT NULL,
            answer_key jsonb,
            grading_mode text NOT NULL CHECK (grading_mode IN ('auto','manual')),
            default_points numeric(8,2) NOT NULL CHECK (default_points >= 0),
            status text NOT NULL CHECK (status IN ('draft','approved','retired')),
            tags jsonb NOT NULL DEFAULT '[]'::jsonb,
            schema_version integer NOT NULL DEFAULT 1,
            UNIQUE (workspace_id, id),
            FOREIGN KEY (workspace_id, course_id) REFERENCES courses(workspace_id, id) ON DELETE CASCADE
        );
        CREATE TABLE assessments (
            id uuid PRIMARY KEY,
            workspace_id uuid NOT NULL,
            course_id uuid NOT NULL,
            title text NOT NULL,
            kind text NOT NULL CHECK (kind IN ('quiz','exam','assignment')),
            status text NOT NULL CHECK (status IN ('draft','published','closed')),
            available_from timestamptz,
            available_until timestamptz,
            duration_min integer CHECK (duration_min IS NULL OR duration_min > 0),
            max_attempts integer CHECK (max_attempts IS NULL OR max_attempts > 0),
            randomize_questions boolean NOT NULL DEFAULT false,
            randomize_options boolean NOT NULL DEFAULT false,
            scoring_policy text NOT NULL CHECK (scoring_policy IN ('best','latest','average','first')),
            release_policy text NOT NULL CHECK (release_policy IN ('immediate','after_close','manual')),
            UNIQUE (workspace_id, id),
            FOREIGN KEY (workspace_id, course_id) REFERENCES courses(workspace_id, id) ON DELETE CASCADE
        );
        CREATE TABLE assessment_questions (
            assessment_id uuid NOT NULL,
            question_id uuid NOT NULL,
            workspace_id uuid NOT NULL,
            position integer NOT NULL,
            points numeric(8,2) NOT NULL CHECK (points >= 0),
            PRIMARY KEY (assessment_id, question_id),
            FOREIGN KEY (workspace_id, assessment_id) REFERENCES assessments(workspace_id, id) ON DELETE CASCADE,
            FOREIGN KEY (workspace_id, question_id) REFERENCES questions(workspace_id, id) ON DELETE RESTRICT
        );
        CREATE TABLE attempts (
            id uuid PRIMARY KEY,
            workspace_id uuid NOT NULL,
            assessment_id uuid NOT NULL,
            user_id uuid NOT NULL REFERENCES users(id),
            attempt_no integer NOT NULL CHECK (attempt_no > 0),
            status text NOT NULL CHECK (status IN ('in_progress','submitted','auto_submitted','grading','graded')),
            started_at timestamptz NOT NULL,
            deadline_at timestamptz,
            submitted_at timestamptz,
            score numeric(8,2),
            max_score numeric(8,2) NOT NULL CHECK (max_score >= 0),
            is_practice boolean NOT NULL DEFAULT false,
            seed integer NOT NULL,
            released_at timestamptz,
            idempotency_key text,
            UNIQUE (assessment_id, user_id, attempt_no),
            UNIQUE (workspace_id, id),
            UNIQUE (workspace_id, assessment_id, user_id, idempotency_key),
            FOREIGN KEY (workspace_id, assessment_id) REFERENCES assessments(workspace_id, id) ON DELETE CASCADE
        );
        CREATE TABLE attempt_questions (
            id uuid PRIMARY KEY,
            workspace_id uuid NOT NULL,
            attempt_id uuid NOT NULL,
            source_question_id uuid,
            position integer NOT NULL,
            points numeric(8,2) NOT NULL CHECK (points >= 0),
            snapshot jsonb NOT NULL,
            UNIQUE (workspace_id, id),
            FOREIGN KEY (workspace_id, attempt_id) REFERENCES attempts(workspace_id, id) ON DELETE CASCADE
        );
        CREATE TABLE attempt_answers (
            id uuid PRIMARY KEY,
            workspace_id uuid NOT NULL,
            attempt_id uuid NOT NULL,
            attempt_question_id uuid NOT NULL UNIQUE,
            answer jsonb,
            answer_version integer NOT NULL DEFAULT 0 CHECK (answer_version >= 0),
            saved_at timestamptz,
            auto_score numeric(8,2),
            manual_score numeric(8,2),
            final_score numeric(8,2),
            feedback text,
            grading_status text NOT NULL CHECK (grading_status IN ('pending','auto_graded','needs_review','graded')),
            UNIQUE (workspace_id, id),
            FOREIGN KEY (workspace_id, attempt_id) REFERENCES attempts(workspace_id, id) ON DELETE CASCADE,
            FOREIGN KEY (workspace_id, attempt_question_id) REFERENCES attempt_questions(workspace_id, id) ON DELETE CASCADE
        );
        CREATE TABLE gradebook_entries (
            id uuid PRIMARY KEY,
            workspace_id uuid NOT NULL,
            course_id uuid NOT NULL,
            assessment_id uuid NOT NULL,
            user_id uuid NOT NULL REFERENCES users(id),
            score numeric(8,2),
            max_score numeric(8,2) NOT NULL,
            best_attempt_id uuid,
            status text NOT NULL,
            computed_at timestamptz NOT NULL,
            UNIQUE (assessment_id, user_id),
            FOREIGN KEY (workspace_id, course_id) REFERENCES courses(workspace_id, id) ON DELETE CASCADE,
            FOREIGN KEY (workspace_id, assessment_id) REFERENCES assessments(workspace_id, id) ON DELETE CASCADE
        );
        """
    )

    for index in [
        "CREATE INDEX ix_memberships_workspace_role_status ON memberships(workspace_id, role_id, status)",
        "CREATE INDEX ix_courses_workspace_status ON courses(workspace_id, status)",
        "CREATE INDEX ix_modules_workspace_course_position ON modules(workspace_id, course_id, position)",
        "CREATE INDEX ix_lessons_workspace_course ON lessons(workspace_id, course_id)",
        "CREATE INDEX ix_grants_workspace_course_user_status ON access_grants(workspace_id, course_id, user_id, status)",
        "CREATE INDEX ix_progress_workspace_user_course ON lesson_progress(workspace_id, user_id, course_id)",
        "CREATE INDEX ix_attempts_workspace_status_deadline ON attempts(workspace_id, status, deadline_at)",
        "CREATE INDEX ix_attempt_answers_workspace_attempt ON attempt_answers(workspace_id, attempt_id)",
        "CREATE INDEX ix_gradebook_workspace_course_user ON gradebook_entries(workspace_id, course_id, user_id)",
    ]:
        op.execute(index)

    # Every direct tenant row uses the same transaction-local setting for reads and writes.
    op.execute(
        """
        DO $$
        DECLARE table_name text;
        BEGIN
            FOREACH table_name IN ARRAY ARRAY[
                'invitations', 'workspace_subscriptions', 'usage_counters', 'courses',
                'modules', 'lessons', 'live_sessions', 'enrollments', 'access_grants',
                'lesson_progress', 'questions', 'assessments', 'assessment_questions',
                'attempts', 'attempt_questions', 'attempt_answers', 'gradebook_entries'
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

        ALTER TABLE workspaces ENABLE ROW LEVEL SECURITY;
        ALTER TABLE workspaces FORCE ROW LEVEL SECURITY;
        CREATE POLICY workspace_root_isolation ON workspaces USING (
            id = NULLIF(current_setting('app.workspace_id', true), '')::uuid
        ) WITH CHECK (
            id = NULLIF(current_setting('app.workspace_id', true), '')::uuid
        );

        ALTER TABLE memberships ENABLE ROW LEVEL SECURITY;
        ALTER TABLE memberships FORCE ROW LEVEL SECURITY;
        CREATE POLICY membership_user_or_workspace ON memberships USING (
            user_id = NULLIF(current_setting('app.user_id', true), '')::uuid
            OR workspace_id = NULLIF(current_setting('app.workspace_id', true), '')::uuid
        ) WITH CHECK (
            workspace_id = NULLIF(current_setting('app.workspace_id', true), '')::uuid
        );

        ALTER TABLE roles ENABLE ROW LEVEL SECURITY;
        ALTER TABLE roles FORCE ROW LEVEL SECURITY;
        CREATE POLICY role_system_or_workspace ON roles USING (
            workspace_id IS NULL
            OR workspace_id = NULLIF(current_setting('app.workspace_id', true), '')::uuid
        ) WITH CHECK (
            workspace_id = NULLIF(current_setting('app.workspace_id', true), '')::uuid
        );

        ALTER TABLE role_permissions ENABLE ROW LEVEL SECURITY;
        ALTER TABLE role_permissions FORCE ROW LEVEL SECURITY;
        CREATE POLICY role_permission_isolation ON role_permissions USING (
            EXISTS (
                SELECT 1 FROM roles r
                WHERE r.id = role_id AND (
                    r.workspace_id IS NULL
                    OR r.workspace_id = NULLIF(current_setting('app.workspace_id', true), '')::uuid
                )
            )
        );
        """
    )


def downgrade() -> None:
    for table in [
        "gradebook_entries",
        "attempt_answers",
        "attempt_questions",
        "attempts",
        "assessment_questions",
        "assessments",
        "questions",
        "lesson_progress",
        "access_grants",
        "enrollments",
        "live_sessions",
        "lessons",
        "modules",
        "courses",
        "usage_counters",
        "workspace_subscriptions",
        "plan_entitlements",
        "plans",
        "features",
        "invitations",
        "memberships",
        "role_permissions",
        "roles",
        "workspaces",
        "sessions",
        "users",
    ]:
        op.execute(f"DROP TABLE IF EXISTS {table} CASCADE")
