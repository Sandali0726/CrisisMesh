-- Read-only baseline checks
SELECT tablename, rowsecurity FROM pg_tables WHERE schemaname='public' ORDER BY tablename;
SELECT extname, nspname FROM pg_extension JOIN pg_namespace ON extnamespace=pg_namespace.oid WHERE extname IN ('pgcrypto','postgis','vector');
SELECT format_type(a.atttypid,a.atttypmod) AS embedding_type FROM pg_attribute a WHERE a.attrelid='public.report_extractions'::regclass AND a.attname='embedding_vector' AND NOT a.attisdropped;
SELECT id, public, file_size_limit, allowed_mime_types FROM storage.buckets WHERE id='report-evidence';
SELECT code, kind, unit FROM public.resource_types ORDER BY code;
SELECT code, capacity, status FROM public.resources ORDER BY code;
SELECT site_code, quantity_available FROM public.resource_inventory ORDER BY site_code;
