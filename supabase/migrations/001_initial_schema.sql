-- CrisisMesh Stage 05 | Initial Supabase/PostgreSQL schema
-- Run in Supabase SQL Editor as a privileged database administrator.
-- Deliberate MVP decisions: public writes only through FastAPI, no public table grants;
-- report location stored as lat/lon with generated PostGIS point; embedding stored as JSONB
-- initially so model dimensions can change without a breaking migration.
BEGIN;
CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS postgis WITH SCHEMA extensions;

CREATE TYPE public.user_role AS ENUM ('citizen','coordinator','responder','admin');
CREATE TYPE public.report_status AS ENUM ('submitted','processing','processed','failed','pending_review','linked');
CREATE TYPE public.job_status AS ENUM ('pending','running','completed','failed');
CREATE TYPE public.incident_status AS ENUM ('detected','under_review','verified','assigned','in_progress','resolved','rejected');
CREATE TYPE public.review_status AS ENUM ('pending','approved','rejected');
CREATE TYPE public.claim_conflict_status AS ENUM ('unresolved','resolved','dismissed');
CREATE TYPE public.priority_level AS ENUM ('p1','p2','p3','p4','unknown');
CREATE TYPE public.resource_kind AS ENUM ('reusable','consumable');
CREATE TYPE public.resource_status AS ENUM ('available','reserved','assigned','in_use','unavailable');
CREATE TYPE public.plan_status AS ENUM ('proposed','approved','rejected','stale','superseded','active','completed','cancelled');
CREATE TYPE public.assignment_status AS ENUM ('reserved','assigned','in_progress','completed','cancelled');
CREATE TYPE public.simulation_status AS ENUM ('draft','completed','failed');

CREATE TABLE public.profiles (
  id uuid PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
  display_name text,
  role public.user_role NOT NULL DEFAULT 'citizen',
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE public.reports (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  reference_code text NOT NULL UNIQUE DEFAULT ('CM-' || upper(substr(replace(gen_random_uuid()::text,'-',''),1,10))),
  reporter_id uuid REFERENCES public.profiles(id) ON DELETE SET NULL,
  description text NOT NULL CHECK (length(trim(description)) BETWEEN 5 AND 5000),
  reported_language text,
  contact_encrypted text, -- optional encrypted blob; avoid plaintext personally identifying information
  latitude double precision NOT NULL CHECK(latitude BETWEEN -90 AND 90),
  longitude double precision NOT NULL CHECK(longitude BETWEEN -180 AND 180),
  location extensions.geography(Point,4326) GENERATED ALWAYS AS
    (extensions.ST_SetSRID(extensions.ST_MakePoint(longitude, latitude),4326)::extensions.geography) STORED,
  observed_at timestamptz,
  status public.report_status NOT NULL DEFAULT 'submitted',
  tracking_token_hash text, -- store only a hash, never a raw tracking token
  idempotency_key text UNIQUE,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX reports_location_gix ON public.reports USING gist(location);
CREATE INDEX reports_created_idx ON public.reports(created_at DESC);

CREATE TABLE public.report_media (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  report_id uuid NOT NULL REFERENCES public.reports(id) ON DELETE CASCADE,
  storage_path text NOT NULL UNIQUE,
  mime_type text NOT NULL CHECK(mime_type IN ('image/jpeg','image/png','image/webp')),
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE public.processing_jobs (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  report_id uuid NOT NULL REFERENCES public.reports(id) ON DELETE CASCADE,
  job_type text NOT NULL DEFAULT 'process_report',
  status public.job_status NOT NULL DEFAULT 'pending',
  attempt_count integer NOT NULL DEFAULT 0 CHECK(attempt_count >= 0),
  max_attempts integer NOT NULL DEFAULT 3 CHECK(max_attempts > 0),
  available_at timestamptz NOT NULL DEFAULT now(),
  locked_at timestamptz,
  lease_owner text,
  last_error text,
  created_at timestamptz NOT NULL DEFAULT now(),
  completed_at timestamptz,
  UNIQUE(report_id,job_type)
);
CREATE INDEX jobs_claim_idx ON public.processing_jobs(status,available_at,created_at);

CREATE TABLE public.report_extractions (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  report_id uuid NOT NULL UNIQUE REFERENCES public.reports(id) ON DELETE CASCADE,
  model_name text NOT NULL,
  language text,
  normalized_text text,
  incident_type text,
  people_count integer CHECK(people_count IS NULL OR people_count >= 0),
  resource_needs jsonb NOT NULL DEFAULT '[]'::jsonb,
  urgency_signals jsonb NOT NULL DEFAULT '[]'::jsonb,
  image_observations jsonb NOT NULL DEFAULT '[]'::jsonb,
  evidence_refs jsonb NOT NULL DEFAULT '[]'::jsonb,
  embedding jsonb, -- optional initial MVP; later replace with vector(n) after choosing an embedding model
  extracted_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE public.incidents (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  title text NOT NULL,
  incident_type text NOT NULL DEFAULT 'unknown',
  status public.incident_status NOT NULL DEFAULT 'detected',
  priority public.priority_level NOT NULL DEFAULT 'unknown',
  latitude double precision NOT NULL CHECK(latitude BETWEEN -90 AND 90),
  longitude double precision NOT NULL CHECK(longitude BETWEEN -180 AND 180),
  location extensions.geography(Point,4326) GENERATED ALWAYS AS
    (extensions.ST_SetSRID(extensions.ST_MakePoint(longitude,latitude),4326)::extensions.geography) STORED,
  version integer NOT NULL DEFAULT 1 CHECK(version >= 1),
  verified_by uuid REFERENCES public.profiles(id),
  verified_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX incidents_location_gix ON public.incidents USING gist(location);
CREATE INDEX incidents_status_priority_idx ON public.incidents(status, priority);

CREATE TABLE public.incident_reports (
  incident_id uuid NOT NULL REFERENCES public.incidents(id) ON DELETE CASCADE,
  report_id uuid NOT NULL REFERENCES public.reports(id) ON DELETE CASCADE,
  relationship text NOT NULL CHECK(relationship IN ('duplicate','supporting','contradictory','update','unrelated','proposed_match')),
  similarity_score double precision CHECK(similarity_score BETWEEN 0 AND 1),
  review_status public.review_status NOT NULL DEFAULT 'pending',
  reviewed_by uuid REFERENCES public.profiles(id),
  reviewed_at timestamptz,
  PRIMARY KEY (incident_id,report_id)
);
CREATE INDEX incident_reports_report_idx ON public.incident_reports(report_id);

CREATE TABLE public.incident_claims (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  incident_id uuid NOT NULL REFERENCES public.incidents(id) ON DELETE CASCADE,
  report_id uuid NOT NULL REFERENCES public.reports(id) ON DELETE CASCADE,
  field_name text NOT NULL,
  value_json jsonb NOT NULL,
  observed_at timestamptz,
  evidence_ref text,
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (id, incident_id)
);
CREATE INDEX claims_incident_field_idx ON public.incident_claims(incident_id,field_name);

CREATE TABLE public.incident_conflicts (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  incident_id uuid NOT NULL REFERENCES public.incidents(id) ON DELETE CASCADE,
  field_name text NOT NULL,
  status public.claim_conflict_status NOT NULL DEFAULT 'unresolved',
  resolution_json jsonb,
  resolution_note text,
  resolved_by uuid REFERENCES public.profiles(id),
  resolved_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE(id, incident_id),
  CHECK (status <> 'resolved' OR (resolved_by IS NOT NULL AND resolution_note IS NOT NULL))
);
CREATE TABLE public.conflict_claims (
  conflict_id uuid NOT NULL,
  incident_id uuid NOT NULL REFERENCES public.incidents(id) ON DELETE CASCADE,
  claim_id uuid NOT NULL,
  PRIMARY KEY(conflict_id,claim_id),
  FOREIGN KEY(conflict_id,incident_id) REFERENCES public.incident_conflicts(id,incident_id) ON DELETE CASCADE,
  FOREIGN KEY(claim_id,incident_id) REFERENCES public.incident_claims(id,incident_id)
);
CREATE INDEX conflicts_incident_status_idx ON public.incident_conflicts(incident_id,status);

CREATE TABLE public.incident_assessments (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  incident_id uuid NOT NULL REFERENCES public.incidents(id) ON DELETE CASCADE,
  suggested_priority public.priority_level NOT NULL DEFAULT 'unknown',
  confirmed_priority public.priority_level,
  rationale text,
  evidence_refs jsonb NOT NULL DEFAULT '[]'::jsonb,
  assessed_by uuid REFERENCES public.profiles(id),
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE public.resource_types (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  code text NOT NULL UNIQUE,
  name text NOT NULL,
  kind public.resource_kind NOT NULL,
  unit text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE public.incident_demands (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  incident_id uuid NOT NULL REFERENCES public.incidents(id) ON DELETE CASCADE,
  resource_type_id uuid NOT NULL REFERENCES public.resource_types(id),
  low_quantity integer NOT NULL CHECK(low_quantity >= 0),
  expected_quantity integer NOT NULL CHECK(expected_quantity >= low_quantity),
  high_quantity integer NOT NULL CHECK(high_quantity >= expected_quantity),
  source text NOT NULL DEFAULT 'unverified_estimate',
  verified_by uuid REFERENCES public.profiles(id),
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE(incident_id,resource_type_id)
);

CREATE TABLE public.resources (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  resource_type_id uuid NOT NULL REFERENCES public.resource_types(id),
  code text NOT NULL UNIQUE,
  name text NOT NULL,
  capacity integer NOT NULL CHECK(capacity > 0),
  status public.resource_status NOT NULL DEFAULT 'available',
  latitude double precision CHECK(latitude BETWEEN -90 AND 90),
  longitude double precision CHECK(longitude BETWEEN -180 AND 180),
  version integer NOT NULL DEFAULT 1 CHECK(version >= 1),
  updated_at timestamptz NOT NULL DEFAULT now(),
  CHECK ((latitude IS NULL) = (longitude IS NULL))
);
CREATE INDEX resources_type_status_idx ON public.resources(resource_type_id,status);

CREATE TABLE public.resource_inventory (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  resource_type_id uuid NOT NULL REFERENCES public.resource_types(id),
  site_code text NOT NULL,
  quantity_available integer NOT NULL DEFAULT 0 CHECK(quantity_available >= 0),
  latitude double precision CHECK(latitude BETWEEN -90 AND 90),
  longitude double precision CHECK(longitude BETWEEN -180 AND 180),
  version integer NOT NULL DEFAULT 1 CHECK(version >= 1),
  UNIQUE(resource_type_id,site_code),
  CHECK ((latitude IS NULL) = (longitude IS NULL))
);

CREATE TABLE public.allocation_plans (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  status public.plan_status NOT NULL DEFAULT 'proposed',
  snapshot_version text NOT NULL,
  solver_status text NOT NULL,
  objective_value numeric,
  metrics jsonb NOT NULL DEFAULT '{}'::jsonb,
  explanation jsonb NOT NULL DEFAULT '{}'::jsonb,
  created_by uuid REFERENCES public.profiles(id),
  approved_by uuid REFERENCES public.profiles(id),
  approved_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE public.allocation_items (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  plan_id uuid NOT NULL REFERENCES public.allocation_plans(id) ON DELETE CASCADE,
  incident_id uuid NOT NULL REFERENCES public.incidents(id),
  resource_id uuid REFERENCES public.resources(id),
  inventory_id uuid REFERENCES public.resource_inventory(id),
  quantity integer NOT NULL CHECK(quantity > 0),
  estimated_cost numeric NOT NULL DEFAULT 0 CHECK(estimated_cost >= 0),
  CHECK (num_nonnulls(resource_id, inventory_id) = 1)
);
CREATE INDEX allocation_items_plan_idx ON public.allocation_items(plan_id);

CREATE TABLE public.simulation_scenarios (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  name text NOT NULL,
  status public.simulation_status NOT NULL DEFAULT 'draft',
  baseline_snapshot jsonb NOT NULL,
  overrides jsonb NOT NULL DEFAULT '{}'::jsonb,
  baseline_result jsonb,
  simulation_result jsonb,
  created_by uuid REFERENCES public.profiles(id),
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE public.assignments (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  allocation_item_id uuid NOT NULL UNIQUE REFERENCES public.allocation_items(id),
  incident_id uuid NOT NULL REFERENCES public.incidents(id),
  resource_id uuid REFERENCES public.resources(id),
  inventory_id uuid REFERENCES public.resource_inventory(id),
  assigned_to uuid REFERENCES public.profiles(id),
  quantity integer NOT NULL CHECK(quantity > 0),
  status public.assignment_status NOT NULL DEFAULT 'reserved',
  approved_by uuid NOT NULL REFERENCES public.profiles(id),
  approved_at timestamptz NOT NULL DEFAULT now(),
  completed_at timestamptz,
  CHECK (num_nonnulls(resource_id, inventory_id) = 1)
);
-- Protect indivisible reusable resources from double active allocation.
CREATE UNIQUE INDEX assignments_active_resource_unique
  ON public.assignments(resource_id)
  WHERE resource_id IS NOT NULL AND status IN ('reserved','assigned','in_progress');

CREATE TABLE public.assignment_updates (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  assignment_id uuid NOT NULL REFERENCES public.assignments(id) ON DELETE CASCADE,
  status public.assignment_status NOT NULL,
  note text,
  updated_by uuid REFERENCES public.profiles(id),
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE public.audit_logs (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  actor_id uuid REFERENCES public.profiles(id),
  action text NOT NULL,
  entity_type text NOT NULL,
  entity_id uuid,
  details jsonb NOT NULL DEFAULT '{}'::jsonb,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX audit_created_idx ON public.audit_logs(created_at DESC);

-- All application tables are private by default; FastAPI uses server credentials
-- and checks user roles and ownership for every operation.
DO $$
DECLARE t text;
BEGIN
  FOREACH t IN ARRAY ARRAY[
    'profiles','reports','report_media','processing_jobs','report_extractions',
    'incidents','incident_reports','incident_claims','incident_conflicts',
    'incident_assessments','conflict_claims','resource_types','incident_demands','resources',
    'resource_inventory','allocation_plans','allocation_items',
    'simulation_scenarios','assignments','assignment_updates','audit_logs'
  ] LOOP
    EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY',t);
    EXECUTE format('REVOKE ALL ON public.%I FROM anon, authenticated',t);
  END LOOP;
END $$;
COMMIT;
