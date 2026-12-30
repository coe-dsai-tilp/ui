-- Demo people for the forum in live mode. For a local throwaway Core database
-- only, after `migrate seed`: two learners (asha, ravi), a forum moderator (meera),
-- the Grievance Officer (gopal), and priya and nisha as authors of Python,
-- Winter 2026 (nisha reads the notes priya writes to her).
-- asha and ravi still enrol through the API (see README).
INSERT INTO app_user (id, oidc_subject, legal_name, display_name, date_of_birth, email, onboarding_ends_at, onboarding_finished_at) VALUES
 ('a0000000-0000-4000-8000-0000000000a1','dev|asha','Asha Learner','Asha','2000-01-10','asha@example.ac.in', now()+interval '7 days', now()),
 ('a0000000-0000-4000-8000-0000000000a2','dev|ravi','Ravi Learner','Ravi','2000-05-02','ravi@example.ac.in', now()+interval '7 days', now()),
 ('a0000000-0000-4000-8000-0000000000a3','dev|meera','Meera Moderator','Meera (moderator)','1988-02-02','meera@example.ac.in', now()+interval '7 days', now()),
 ('a0000000-0000-4000-8000-0000000000a4','dev|gopal','Gopal Officer','Grievance Officer','1980-07-07','gopal@example.ac.in', now()+interval '7 days', now()),
 ('a0000000-0000-4000-8000-0000000000a6','dev|nisha','Nisha Author','Nisha (author)','1990-03-03','nisha@example.ac.in', now()+interval '7 days', now())
ON CONFLICT (id) DO NOTHING;
INSERT INTO role_grant (id, user_id, role_id, scope_type, scope_id, granted_by)
 SELECT 'b0000000-0000-4000-8000-0000000000a3','a0000000-0000-4000-8000-0000000000a3', id, 'platform', NULL, NULL FROM role WHERE name='forum_moderator'
ON CONFLICT (id) DO NOTHING;
INSERT INTO role_grant (id, user_id, role_id, scope_type, scope_id, granted_by)
 SELECT 'b0000000-0000-4000-8000-0000000000a4','a0000000-0000-4000-8000-0000000000a4', id, 'platform', NULL, NULL FROM role WHERE name='grievance_officer'
ON CONFLICT (id) DO NOTHING;
INSERT INTO role_grant (id, user_id, role_id, scope_type, scope_id, granted_by)
 SELECT 'b0000000-0000-4000-8000-0000000000a5','a0000000-0000-4000-8000-000000000001', id, 'run', 'd0000000-0000-4000-8000-000000000003', NULL FROM role WHERE name='author'
ON CONFLICT (id) DO NOTHING;
INSERT INTO role_grant (id, user_id, role_id, scope_type, scope_id, granted_by)
 SELECT 'b0000000-0000-4000-8000-0000000000a6','a0000000-0000-4000-8000-0000000000a6', id, 'run', 'd0000000-0000-4000-8000-000000000003', NULL FROM role WHERE name='author'
ON CONFLICT (id) DO NOTHING;
