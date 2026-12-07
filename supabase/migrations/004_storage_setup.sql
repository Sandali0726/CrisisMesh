-- Reproduce the verified private evidence bucket on a fresh Supabase project.
-- No client storage policies are added; privileged backend access only.
BEGIN;
INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
VALUES ('report-evidence', 'report-evidence', false, 10485760,
        ARRAY['image/jpeg','image/png','image/webp'])
ON CONFLICT (id) DO NOTHING;
COMMIT;
