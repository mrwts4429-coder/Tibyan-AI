-- Allow the service-role insert trigger to append audit rows.
-- Public, anon, and authenticated remain unable to access this table.
GRANT INSERT ON public.chunk_status_log TO service_role;
GRANT USAGE, SELECT ON SEQUENCE public.chunk_status_log_id_seq TO service_role;
