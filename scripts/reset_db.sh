#!/bin/bash

# Database connection parameters
# DB_HOST="localhost"
#DB_HOST="cyphera-db-dev.cjwqc0yo6vzw.us-east-1.rds.amazonaws.com"
DB_PORT="5432"
DB_NAME="cyphera"

# DB_USER="natefikru"
# DB_PASSWORD="*zCX1<XA9:d4"

# Path to init SQL script
INIT_SCRIPT="libs/go/db/init-scripts/01-init.sql"

# Check if PostgreSQL is running (for local development)
if [ "$DB_HOST" = "localhost" ] || [ -z "$DB_HOST" ]; then
    echo "Checking if PostgreSQL Docker container is running..."
    
    # Check if docker-compose is available
    if command -v docker-compose &> /dev/null; then
        # Check if postgres container exists and is running
        if ! docker-compose ps | grep -q "postgres.*running"; then
            echo "PostgreSQL container is not running. Starting it now..."
            docker-compose up -d postgres
            
            # Wait for PostgreSQL to be ready
            echo "Waiting for PostgreSQL to start..."
            sleep 5
            
            # Wait until PostgreSQL is ready to accept connections
            until PGPASSWORD=$DB_PASSWORD psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d postgres -c '\q' 2>/dev/null; do
                echo "Waiting for PostgreSQL to be ready..."
                sleep 2
            done
            echo "PostgreSQL is ready!"
        else
            echo "PostgreSQL container is already running."
        fi
    else
        echo "docker-compose not found. Please ensure PostgreSQL is running manually."
    fi
fi

echo "Connecting to database, dropping all tables and custom types..."

# Connect to the database and perform operations
PGPASSWORD=$DB_PASSWORD psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME << EOF
-- Drop all tables in the public schema
DO \$\$ DECLARE
    r RECORD;
BEGIN
    -- Disable foreign key checks while dropping tables
    FOR r IN (SELECT tablename FROM pg_tables WHERE schemaname = 'public') LOOP
        EXECUTE 'DROP TABLE IF EXISTS ' || quote_ident(r.tablename) || ' CASCADE';
    END LOOP;
END \$\$;

-- Drop all custom types
DO \$\$ DECLARE
    r RECORD;
BEGIN
    FOR r IN (SELECT typname FROM pg_type WHERE typnamespace = 'public'::regnamespace AND typtype = 'e') LOOP
        EXECUTE 'DROP TYPE IF EXISTS ' || quote_ident(r.typname) || ' CASCADE';
    END LOOP;
END \$\$;

-- Drop all extensions
DROP EXTENSION IF EXISTS "uuid-ossp" CASCADE;
EOF

echo "Database reset complete. Initializing with new schema..."

# Run the initialization script
PGPASSWORD=$DB_PASSWORD psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -f $INIT_SCRIPT

echo "Database initialization complete!"

# Check if we're running locally (docker-compose environment)
if [ "$DB_HOST" = "localhost" ] || [ -z "$DB_HOST" ]; then
    echo "Restarting PostgreSQL to clear cached query plans..."
    
    # Check if docker-compose is available and postgres container is running
    if command -v docker-compose &> /dev/null; then
        if docker-compose ps | grep -q cyphera-db; then
            docker-compose restart postgres
            echo "PostgreSQL restarted. Waiting for it to be ready..."
            sleep 3
            
            # Wait for PostgreSQL to be ready
            until PGPASSWORD=$DB_PASSWORD psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -c '\q' 2>/dev/null; do
                echo "Waiting for PostgreSQL to be ready..."
                sleep 1
            done
            echo "PostgreSQL is ready!"
        else
            echo "PostgreSQL container not found. Skipping restart."
        fi
    else
        echo "docker-compose not found. Skipping PostgreSQL restart."
    fi
else
    echo "Remote database detected. Skipping PostgreSQL restart."
    echo "Note: You may need to restart your application to clear connection pool caches."
fi

echo "Database reset and initialization complete!" 
