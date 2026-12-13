const path = require('path');
const mysql = require('mysql2/promise');

require('dotenv').config({
    path: path.resolve(__dirname, '../../.env')
});

const REQUIRED_ENV_VARS = ['DB_HOST', 'DB_USER', 'DB_PASSWORD', 'DB_NAME'];

/**
 * Validates required database environment variables without exposing their values.
 */
function validateEnv() {
    const missingVars = REQUIRED_ENV_VARS.filter((key) => {
        const value = process.env[key];
        // Allow an intentionally empty DB_PASSWORD for passwordless local setups; only reject undefined.
        if (key === 'DB_PASSWORD') {
            return value === undefined;
        }
        return value === undefined || value.trim() === '';
    });

    if (missingVars.length > 0) {
        throw new Error(
            `Missing required database environment variables: ${missingVars.join(', ')}`
        );
    }

    if (process.env.DB_PORT !== undefined && process.env.DB_PORT.trim() !== '') {
        const parsedPort = Number(process.env.DB_PORT);
        if (!Number.isInteger(parsedPort) || parsedPort <= 0 || parsedPort > 65535) {
            throw new Error('Invalid DB_PORT environment variable: must be an integer between 1 and 65535.');
        }
    }
}

validateEnv();

const pool = mysql.createPool({
    host: process.env.DB_HOST,
    port: Number(process.env.DB_PORT) || 3306,
    user: process.env.DB_USER,
    password: process.env.DB_PASSWORD,
    database: process.env.DB_NAME,
    charset: 'utf8mb4',
    // Intended only for local development with DB_HOST=127.0.0.1 when MySQL uses caching_sha2_password without TLS.
    allowPublicKeyRetrieval: true,
    waitForConnections: true,
    connectionLimit: 10,
    queueLimit: 0
});

module.exports = pool;
