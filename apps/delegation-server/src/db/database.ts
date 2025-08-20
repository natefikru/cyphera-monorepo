import { Pool, PoolClient } from 'pg';
import { logger } from '../utils/utils';

/**
 * Database connection pool
 */
let pool: Pool | null = null;

/**
 * 
 * Build database connection string from individual parameters
 */
function buildConnectionString(): string | null {
  const host = process.env.DB_HOST;
  const port = process.env.DB_PORT || '5432';
  const database = process.env.DB_NAME;
  const user = process.env.DB_USER;
  const password = process.env.DB_PASSWORD;
  
  // Log what we have (without exposing passwords)
  logger.info('Database connection parameters check:', {
    hasHost: !!host,
    host: host ? `${host.substring(0, 10)}...` : 'not set',
    hasPort: !!port,
    port: port,
    hasDatabase: !!database,
    database: database,
    hasUser: !!user,
    user: user,
    hasPassword: !!password,
    passwordLength: password ? password.length : 0
  });
  
  // Validate all required parameters are present and not empty
  if (!host || host.trim() === '') {
    logger.error('DB_HOST is missing or empty');
    return null;
  }
  if (!database || database.trim() === '') {
    logger.error('DB_NAME is missing or empty');
    return null;
  }
  if (!user || user.trim() === '') {
    logger.error('DB_USER is missing or empty');
    return null;
  }
  if (!password || password.trim() === '') {
    logger.error('DB_PASSWORD is missing or empty');
    return null;
  }
  
  // Build connection string from individual parameters
  const sslMode = process.env.DB_SSL_MODE || 'require'; // Default to require for AWS RDS
  const connectionString = `postgresql://${user}:${password}@${host}:${port}/${database}?sslmode=${sslMode}`;
  
  // Log success (without exposing the full connection string)
  logger.info('Successfully built database connection string', {
    format: 'postgresql://[user]:[password]@[host]:[port]/[database]?sslmode=[mode]',
    sslMode: sslMode
  });
  
  return connectionString;
}

/**
 * Test database connection
 */
async function testConnection(): Promise<void> {
  if (!pool) {
    throw new Error('Database pool not initialized');
  }
  
  try {
    logger.info('Testing database connection...');
    const client = await pool.connect();
    
    try {
      // Run a simple query to verify connection
      const result = await client.query('SELECT NOW() as current_time, current_database() as database');
      logger.info('Database connection test successful:', {
        currentTime: result.rows[0].current_time,
        database: result.rows[0].database
      });
    } finally {
      // Always release the client back to the pool
      client.release();
    }
  } catch (error) {
    logger.error('Database connection test failed:', error);
    throw error;
  }
}

/**
 * Initialize database connection pool
 */
export function initializeDatabase(): Pool {
  if (pool) {
    logger.info('Database pool already initialized, returning existing pool');
    return pool;
  }

  logger.info('Initializing database connection pool...');

  // Try multiple sources for database connection
  // 1. First try the full connection string
  let connectionString = process.env.DATABASE_URL || 
                          process.env.DATABASE_CONNECTION_STRING ||
                          process.env.TEST_DATABASE_URL;
  
  if (connectionString) {
    logger.info('Using DATABASE_URL or DATABASE_CONNECTION_STRING from environment');
  }
  
  // 2. If no connection string, try to build from individual parameters
  if (!connectionString) {
    logger.info('No DATABASE_URL found, attempting to build from individual parameters...');
    const builtString = buildConnectionString();
    if (builtString) {
      connectionString = builtString;
      logger.info('Built database connection string from individual parameters');
    }
  }
  
  if (!connectionString) {
    logger.error('Database connection not found in environment variables');
    logger.error('Checked: DATABASE_URL, DATABASE_CONNECTION_STRING, TEST_DATABASE_URL');
    logger.error('Also checked individual params: DB_HOST, DB_NAME, DB_USER, DB_PASSWORD');
    logger.error('Current DB-related env vars:', Object.keys(process.env).filter(key => 
      key.includes('DATABASE') || key.includes('DB_')));
    throw new Error('Database connection parameters required. Provide either DATABASE_URL or individual DB_* parameters');
  }

  // Validate the connection string format
  if (!connectionString.startsWith('postgresql://') && !connectionString.startsWith('postgres://')) {
    logger.error('Invalid connection string format. Must start with postgresql:// or postgres://', {
      receivedPrefix: connectionString.substring(0, 15)
    });
    throw new Error('Invalid database connection string format');
  }

  try {
    pool = new Pool({
      connectionString,
      max: 10, // Maximum number of clients in the pool
      idleTimeoutMillis: 30000,
      connectionTimeoutMillis: 2000,
    });

    pool.on('error', (err) => {
      logger.error('Unexpected error on idle database client', err);
    });

    logger.info('Database connection pool created successfully');
    
    // Test the connection to ensure it actually works
    testConnection().catch(err => {
      logger.error('Database connection test failed:', err);
    });
    
    return pool;
  } catch (error) {
    logger.error('Failed to create database pool:', error);
    throw error;
  }
}

/**
 * Get a client from the pool
 */
export async function getClient(): Promise<PoolClient> {
  if (!pool) {
    initializeDatabase();
  }
  return pool!.connect();
}

/**
 * Execute a query
 */
export async function query<T = any>(
  text: string,
  params?: any[]
): Promise<{ rows: T[]; rowCount: number }> {
  if (!pool) {
    initializeDatabase();
  }
  
  try {
    const result = await pool!.query(text, params);
    return {
      rows: result.rows as T[],
      rowCount: result.rowCount || 0
    };
  } catch (error) {
    logger.error('Database query error:', { error, query: text, params });
    throw error;
  }
}

/**
 * Close database connection pool
 */
export async function closeDatabase(): Promise<void> {
  if (pool) {
    await pool.end();
    pool = null;
    logger.info('Database connection pool closed');
  }
}