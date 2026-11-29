-- Run once as database owner AFTER 01_schema.sql and 02_permissions.sql.
-- Replace the placeholder with the exact SUPABASE_EMAIL used by ingestion.
-- Passwords and API keys must NOT be placed in this file.
BEGIN;
DO $$
DECLARE ingestion_email text := 'REPLACE_WITH_SUPABASE_EMAIL';
        account_id uuid;
        matches integer;
BEGIN
  SELECT count(*), (array_agg(id))[1] INTO matches, account_id
  FROM auth.users WHERE lower(email)=lower(trim(ingestion_email));
  IF matches <> 1 THEN
    RAISE EXCEPTION 'Expected exactly one Supabase Auth user for the ingestion email; replace the placeholder with SUPABASE_EMAIL.';
  END IF;
  INSERT INTO directory_private.ingestion_accounts(user_id) VALUES(account_id)
  ON CONFLICT(user_id) DO NOTHING;
END $$;
COMMIT;
