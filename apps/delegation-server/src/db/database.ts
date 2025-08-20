import { Pool, PoolClient } from 'pg';
import { logger } from '../utils/utils';

/**
 * Database connection pool
 */
let pool: Pool | null = null;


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
  
  let poolConfig: any = {
    max: 10, // Maximum number of clients in the pool
    idleTimeoutMillis: 30000,
    connectionTimeoutMillis: 10000, // Increased from 2000ms to 10000ms for RDS
    statement_timeout: 30000, // 30 seconds for statement execution
    query_timeout: 30000, // 30 seconds for query execution
  };
  
  // Use individual parameters directly for better control and debugging
  logger.info('Using individual database parameters...');
  
  const host = process.env.DB_HOST;
  const port = process.env.DB_PORT || '5432';
  const database = process.env.DB_NAME;
  const user = process.env.DB_USER;
  const password = process.env.DB_PASSWORD;
  const sslMode = process.env.DB_SSL_MODE || 'require';
  
  // Log what we have (without exposing passwords)
  logger.info('Database connection parameters:', {
    hasHost: !!host,
    host: host ? `${host.substring(0, 20)}...` : 'not set',
    port: port,
    database: database,
    user: user,
    hasPassword: !!password,
    passwordLength: password ? password.length : 0,
    sslMode: sslMode
  });
  
  // Validate all required parameters
  if (!host || !database || !user || !password) {
    logger.error('Missing required database parameters');
    logger.error('Required: DB_HOST, DB_NAME, DB_USER, DB_PASSWORD');
    logger.error('Current DB-related env vars:', Object.keys(process.env).filter(key => 
      key.includes('DATABASE') || key.includes('DB_')));
    throw new Error('Database connection parameters required: DB_HOST, DB_NAME, DB_USER, DB_PASSWORD');
  }
  
  // Use individual parameters directly (avoids connection string parsing issues)
  poolConfig = {
    ...poolConfig,
    host: host,
    port: parseInt(port),
    database: database,
    user: user,
    password: password,
    ssl: sslMode === 'require' ? { rejectUnauthorized: false } : false
  };
  
  logger.info('Using direct connection parameters (not connection string)');
  
  // Also log a connection string format for debugging (without password)
  const debugConnString = `postgresql://${user}:****@${host}:${port}/${database}?sslmode=${sslMode}`;
  logger.info('Connection string format (for debugging):', debugConnString);

  try {
    pool = new Pool(poolConfig);

    pool.on('error', (err) => {
      logger.error('Unexpected error on idle database client', err);
    });

    logger.info('Database connection pool created successfully');
    
    // Test the connection asynchronously (don't block initialization)
    // This helps avoid startup issues while still providing diagnostics
    setTimeout(() => {
      testConnection().catch(err => {
        logger.error('Database connection test failed:', err);
        logger.error('Connection test error details:', {
          message: err.message,
          code: err.code,
          errno: err.errno,
          syscall: err.syscall,
          hostname: err.hostname
        });
      });
    }, 1000); // Delay test by 1 second to let the pool initialize
    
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