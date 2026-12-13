const pool = require('../src/config/database');

const EXPECTED_TABLES = Object.freeze([
    'users',
    'skills',
    'user_skills',
    'exchange_requests',
    'sessions',
    'messages',
    'reviews',
    'notifications',
    'saved_users'
]);

/**
 * Verifies in read-only mode that all expected tables exist in INFORMATION_SCHEMA
 * for the active database and that SELECT queries execute against each table.
 */
async function verifyDatabase() {
    try {
        const [contextRows] = await pool.query('SELECT DATABASE() AS active_db');
        const activeDb = contextRows[0] && contextRows[0].active_db;

        if (!activeDb) {
            throw new Error('No active database selected for verification.');
        }

        const [tableRows] = await pool.query(
            `SELECT TABLE_NAME, ENGINE
             FROM INFORMATION_SCHEMA.TABLES
             WHERE TABLE_SCHEMA = DATABASE()
               AND TABLE_TYPE = 'BASE TABLE'
             ORDER BY TABLE_NAME`
        );

        const existingTables = new Map(
            tableRows.map((row) => [row.TABLE_NAME, row.ENGINE || 'UNKNOWN'])
        );

        const missingTables = [];
        const failedSelects = [];

        console.log(`Verifying ${EXPECTED_TABLES.length} expected database tables (read-only)...`);

        for (const tableName of EXPECTED_TABLES) {
            if (!existingTables.has(tableName)) {
                missingTables.push(tableName);
                console.error(`[MISSING] ${tableName} - not found in INFORMATION_SCHEMA.TABLES`);
                continue;
            }

            const engine = existingTables.get(tableName);

            try {
                // Table names come strictly from the hardcoded EXPECTED_TABLES allowlist.
                const [countRows] = await pool.query(
                    `SELECT COUNT(*) AS row_count FROM \`${tableName}\``
                );
                const rowCount = Number(countRows[0].row_count);
                console.log(
                    `[OK] ${tableName} (engine: ${engine}) - SELECT query succeeded (rows: ${rowCount})`
                );
            } catch (queryError) {
                failedSelects.push({ tableName, message: queryError.message });
                console.error(
                    `[ERROR] ${tableName} - SELECT query failed: ${queryError.message}`
                );
            }
        }

        const [fkRows] = await pool.query(
            `SELECT COUNT(*) AS fk_count
             FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS
             WHERE TABLE_SCHEMA = DATABASE()
               AND CONSTRAINT_TYPE = 'FOREIGN KEY'`
        );
        const [triggerRows] = await pool.query(
            `SELECT COUNT(*) AS trigger_count
             FROM INFORMATION_SCHEMA.TRIGGERS
             WHERE TRIGGER_SCHEMA = DATABASE()`
        );

        const fkCount = Number(fkRows[0].fk_count);
        const triggerCount = Number(triggerRows[0].trigger_count);

        console.log(
            `Schema metadata check (read-only): ${existingTables.size} base table(s), ${fkCount} foreign key(s), ${triggerCount} trigger(s).`
        );

        if (missingTables.length > 0 || failedSelects.length > 0) {
            throw new Error(
                `Verification failed: ${missingTables.length} missing table(s), ${failedSelects.length} failed SELECT query(ies).`
            );
        }

        console.log('Database verification passed: all 9 expected tables exist and support SELECT queries.');
    } catch (error) {
        console.error('Database verification error:', error.message);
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

if (require.main === module) {
    verifyDatabase();
}

module.exports = {
    EXPECTED_TABLES,
    verifyDatabase
};
