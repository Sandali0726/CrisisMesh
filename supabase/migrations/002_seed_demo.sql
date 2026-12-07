-- Fictional demo data. No actual disaster reports or coordinates of actual incidents.
BEGIN;
INSERT INTO public.resource_types (code,name,kind,unit) VALUES
('BOAT','Rescue boat','reusable','persons'),
('FOOD','Food packs','consumable','packs'),
('WATER','Drinking water','consumable','litres')
ON CONFLICT(code) DO NOTHING;

INSERT INTO public.resources (resource_type_id,code,name,capacity,status,latitude,longitude)
SELECT id,'BOAT-DEMO-01','Demo Rescue Boat 1',6,'available',6.93,79.97
FROM public.resource_types WHERE code='BOAT'
ON CONFLICT(code) DO NOTHING;
INSERT INTO public.resources (resource_type_id,code,name,capacity,status,latitude,longitude)
SELECT id,'BOAT-DEMO-02','Demo Rescue Boat 2',6,'available',6.95,79.96
FROM public.resource_types WHERE code='BOAT'
ON CONFLICT(code) DO NOTHING;

INSERT INTO public.resource_inventory(resource_type_id,site_code,quantity_available,latitude,longitude)
SELECT id,'DEMO-SITE-A',100,6.94,79.98
FROM public.resource_types WHERE code='FOOD'
ON CONFLICT(resource_type_id,site_code) DO NOTHING;
INSERT INTO public.resource_inventory(resource_type_id,site_code,quantity_available,latitude,longitude)
SELECT id,'DEMO-SITE-A',200,6.94,79.98
FROM public.resource_types WHERE code='WATER'
ON CONFLICT(resource_type_id,site_code) DO NOTHING;
COMMIT;
