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

  // Try multiple sources for database connection
  // 1. First try the full connection string
  let connectionString = process.env.DATABASE_URL || 
                          process.env.DATABASE_CONNECTION_STRING ||
                          process.env.TEST_DATABASE_URL;
  
  let poolConfig: any = {
    max: 10, // Maximum number of clients in the pool
    idleTimeoutMillis: 30000,
    connectionTimeoutMillis: 2000,
  };
  
  if (connectionString) {
    logger.info('Using DATABASE_URL or DATABASE_CONNECTION_STRING from environment');
    
    // Validate the connection string format
    if (!connectionString.startsWith('postgresql://') && !connectionString.startsWith('postgres://')) {
      logger.error('Invalid connection string format. Must start with postgresql:// or postgres://', {
        receivedPrefix: connectionString.substring(0, 15)
      });
      throw new Error('Invalid database connection string format');
    }
    
    poolConfig.connectionString = connectionString;
  } else {
    // 2. If no connection string, try to use individual parameters directly
    logger.info('No DATABASE_URL found, using individual parameters directly...');
    
    const host = process.env.DB_HOST;
    const port = process.env.DB_PORT || '5432';
    const database = process.env.DB_NAME;
    const user = process.env.DB_USER;
    const password = process.env.DB_PASSWORD;
    const sslMode = process.env.DB_SSL_MODE || 'require';
    
    // Log what we have (without exposing passwords)
    logger.info('Database connection parameters:', {
      hasHost: !!host,
      host: host ? `${host.substring(0, 10)}...` : 'not set',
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
      throw new Error('Database connection parameters required. Provide either DATABASE_URL or individual DB_* parameters');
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
  }

  try {
    pool = new Pool(poolConfig);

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