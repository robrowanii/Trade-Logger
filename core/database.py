import sqlite3
import pandas as pd

DB_PATH = 'trades.db'

__all__ = ['init_db', 'insert_trade', 'get_all_trades', 'nuke_ledger', 'delete_trade', 'set_setting', 'get_setting', 'update_trade_context']

def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute("""CREATE TABLE IF NOT EXISTS master_ledger (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT,
            quantity REAL,
            ticker TEXT,
            asset_class TEXT,
            direction TEXT,
            strike_legs TEXT,
            entry_price REAL,
            exit_price REAL,
            stop_loss REAL,
            take_profit REAL,
            setup TEXT,
            grade TEXT,
            pre_emotion TEXT,
            post_emotion TEXT,
            violations TEXT,
            notes TEXT,
            pnl REAL
        )""")
        cursor.execute("""CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)""")
        conn.commit()

def insert_trade(trade_data):
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        sql = """INSERT INTO master_ledger (
                    date, ticker, asset_class, direction, strike_legs, quantity,
                    entry_price, exit_price, stop_loss, take_profit,
                    setup, grade, pre_emotion, post_emotion, violations, notes, pnl
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"""
        values = (
            trade_data.get('date'), trade_data.get('ticker'), trade_data.get('asset_class'),
            trade_data.get('direction'), trade_data.get('strike_legs'), trade_data.get('quantity'),
            trade_data.get('entry_price'), trade_data.get('exit_price'), trade_data.get('stop_loss'),
            trade_data.get('take_profit'), trade_data.get('setup'), trade_data.get('grade'),
            trade_data.get('pre_emotion'), trade_data.get('post_emotion'), trade_data.get('violations'),
            trade_data.get('notes'), trade_data.get('pnl')
        )
        cursor.execute(sql, values)
        conn.commit()

def get_all_trades():
    try:
        with sqlite3.connect(DB_PATH) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM master_ledger ORDER BY id DESC")
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
    except Exception as e:
        print(f"Error reading DB: {e}")
        return []

def nuke_ledger():
    try:
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM master_ledger")
            cursor.execute("DELETE FROM sqlite_sequence WHERE name='master_ledger'")
            conn.commit()
    except Exception as e:
        print(f"Error nuking DB: {e}")

def delete_trade(trade_id):
    try:
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM master_ledger WHERE id = ?", (trade_id,))
            conn.commit()
    except Exception as e:
        print(f"Error deleting trade: {e}")

def set_setting(key, value):
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute('INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)', (key, str(value)))
        conn.commit()

def get_setting(key, default=None):
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT value FROM settings WHERE key = ?', (key,))
        row = cursor.fetchone()
        return row[0] if row else default

def update_trade_context(trade_id, setup, grade, emotion):
    with sqlite3.connect(DB_PATH) as conn:
        try:
            cursor = conn.cursor()
            try:
                cursor.execute('UPDATE master_ledger SET setup = ?, grade = ?, pre_emotion = ? WHERE id = ?', (setup, grade, emotion, trade_id))
            except:
                cursor.execute('UPDATE master_ledger SET setup = ?, setup_grade = ?, emotion_pre = ? WHERE id = ?', (setup, grade, emotion, trade_id))
            conn.commit()
        except Exception as e:
            print(f"DB Context Update Error: {e}")

if __name__ == '__main__':
    init_db()
