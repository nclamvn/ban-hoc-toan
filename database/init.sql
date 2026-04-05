-- Database initialization script — runs once on first Postgres container start
-- The POSTGRES_DB env var already creates the main database; this file is a placeholder
-- for future extensions (e.g., CREATE EXTENSION, seed data).

-- Ensure the database exists (POSTGRES_DB handles this, but kept for clarity)
SELECT 'CREATE DATABASE banhoctoan'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'banhoctoan')\gexec
