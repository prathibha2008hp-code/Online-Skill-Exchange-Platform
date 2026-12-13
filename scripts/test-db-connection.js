const pool = require('../src/config/database');

/**
 * Verifies MySQL pool connectivity with a read-only SELECT 1 query
 * and closes the pool cleanly afterward.
 */
async function testDatabaseConnection() {
    try {
        const [rows] = await pool.query('SELECT 1 AS connection_test');

        if (rows.length > 0 && rows[0].connection_test === 1) {
            console.log('Database connection successful: SELECT 1 AS connection_test returned 1.');
        } else {
            throw new Error('Unexpected response from database connection test query.');
        }
    } catch (error) {
        console.error('Database connection failed:', error.message);
        process.exitCode = 1;
    } finally {
        try {
            await pool.end();
        } catch (closeError) {
            console.error('Failed to close database pool:', closeError.message);
            process.exitCode = 1;
        }
    }
}

testDatabaseConnection();
