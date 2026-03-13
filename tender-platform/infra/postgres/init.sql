-- Initialize core database extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- Basic setup confirming database exists
SELECT 'Database initialized successfully' as status;
