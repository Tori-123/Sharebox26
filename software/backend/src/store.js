import { DatabaseSync } from 'node:sqlite'
import { randomUUID } from 'node:crypto'

// The cabinet is a small transactional aggregate. Each entity is one row, not a
// client snapshot. BEGIN IMMEDIATE serializes queue promotion with stock changes.
const tables = [
  'people',
  'boxes',
  'items',
  'tickets',
  'quotes',
  'orders',
  'moves',
  'cases',
  'scores',
  'jobs',
]
export const id = () => randomUUID()
export function database(file) {
  const sql = new DatabaseSync(file)
  sql.exec(`PRAGMA busy_timeout=5000; PRAGMA journal_mode=WAL;
    CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, uid TEXT, expires INTEGER);
    CREATE TABLE IF NOT EXISTS media(id TEXT PRIMARY KEY, bytes BLOB);
    CREATE TABLE IF NOT EXISTS audit(seq INTEGER PRIMARY KEY, at INTEGER, actor TEXT, action TEXT, target TEXT, result TEXT);
    CREATE TABLE IF NOT EXISTS receipts(uid TEXT, key TEXT, digest TEXT, response TEXT, PRIMARY KEY(uid,key));`)
  for (const t of tables)
    sql.exec(
      `CREATE TABLE IF NOT EXISTS ${t}(id TEXT PRIMARY KEY, body TEXT NOT NULL CHECK(json_valid(body)))`
    )
  sql.exec(`CREATE UNIQUE INDEX IF NOT EXISTS live_ticket ON tickets(json_extract(body,'$.box'),json_extract(body,'$.uid')) WHERE json_extract(body,'$.end') IS NULL;
    CREATE UNIQUE INDEX IF NOT EXISTS occupied ON items(json_extract(body,'$.box'),json_extract(body,'$.cell')) WHERE json_extract(body,'$.cell') IS NOT NULL AND json_extract(body,'$.state') NOT IN ('sold','removed');
    CREATE UNIQUE INDEX IF NOT EXISTS credit_event ON scores(json_extract(body,'$.order'),json_extract(body,'$.kind'));
    CREATE UNIQUE INDEX IF NOT EXISTS payment_ref ON orders(json_extract(body,'$.payRef'));`)
  function transaction(fn) {
    sql.exec('BEGIN IMMEDIATE')
    try {
      const state = {}
      const originals = new Map()
      for (const t of tables) {
        state[t] = sql
          .prepare('SELECT body FROM ' + t + ' ORDER BY rowid')
          .all()
          .map((r) => {
            const row = JSON.parse(r.body)
            originals.set(row, r.body)
            return row
          })
      }
      const result = fn(state, sql)
      for (const t of tables) {
        for (const row of state[t]) {
          const str = JSON.stringify(row)
          if (originals.get(row) !== str) {
            sql
              .prepare(
                'INSERT INTO ' + t + ' VALUES (?,?) ON CONFLICT(id) DO UPDATE SET body=excluded.body'
              )
              .run(row.id, str)
          }
        }
      }
      sql.exec('COMMIT')
      return result
    } catch (err) {
      sql.exec('ROLLBACK')
      throw err
    }
  }
  return { sql, transaction, close: () => sql.close() }
}
