/**
 * Structured logging utility
 */
interface Logger {
  debug(message: string, ...args: any[]): void;
  info(message: string, ...args: any[]): void;
  warn(message: string, ...args: any[]): void;
  error(message: string, ...args: any[]): void;
}

class ConsoleLogger implements Logger {
  private level: string;
  private levels = { debug: 0, info: 1, warn: 2, error: 3 };

  constructor(level = 'info') {
    this.level = level;
  }

  private shouldLog(level: string): boolean {
    return this.levels[level as keyof typeof this.levels] >= 
           this.levels[this.level as keyof typeof this.levels];
  }

  private format(level: string, message: string, ...args: any[]): string {
    const timestamp = new Date().toISOString();
    const prefix = level.toUpperCase().padEnd(5);
    const argsStr = args.length > 0 ? ` ${args.map(a => 
      typeof a === 'object' ? JSON.stringify(a) : String(a)
    ).join(' ')}` : '';
    
    return `${timestamp} [${prefix}] ${message}${argsStr}`;
  }

  debug(message: string, ...args: any[]): void {
    if (this.shouldLog('debug')) {
      console.log(this.format('debug', message, ...args));
    }
  }

  info(message: string, ...args: any[]): void {
    if (this.shouldLog('info')) {
      console.log(this.format('info', message, ...args));
    }
  }

  warn(message: string, ...args: any[]): void {
    if (this.shouldLog('warn')) {
      console.warn(this.format('warn', message, ...args));
    }
  }

  error(message: string, ...args: any[]): void {
    if (this.shouldLog('error')) {
      console.error(this.format('error', message, ...args));
    }
  }
}

export const logger = new ConsoleLogger(process.env.LOG_LEVEL || 'info');