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
  
  if (host && database && user && password) {
    // Build connection string from individual parameters
    const sslMode = process.env.DB_SSL_MODE || 'require'; // Default to require for AWS RDS
    return `postgresql://${user}:${password}@${host}:${port}/${database}?sslmode=${sslMode}`;
  }
  
  return null;
}

/**
 * Initialize database connection pool
 */
export function initializeDatabase(): Pool {
  if (pool) {
    return pool;
  }

  // Try multiple sources for database connection
  // 1. First try the full connection string
  let connectionString = process.env.DATABASE_URL || 
                          process.env.DATABASE_CONNECTION_STRING ||
                          process.env.TEST_DATABASE_URL;
  
  // 2. If no connection string, try to build from individual parameters
  if (!connectionString) {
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

  pool = new Pool({
    connectionString,
    max: 10, // Maximum number of clients in the pool
    idleTimeoutMillis: 30000,
    connectionTimeoutMillis: 2000,
  });

  pool.on('error', (err) => {
    logger.error('Unexpected error on idle database client', err);
  });

  logger.info('Database connection pool initialized');
  return pool;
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