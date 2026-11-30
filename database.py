import aiosqlite
import os
from config import DATABASE_PATH


async def init_db():
    os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY,
                telegram_id INTEGER UNIQUE NOT NULL,
                username TEXT,
                full_name TEXT,
                phone TEXT,
                wins INTEGER DEFAULT 0,
                losses INTEGER DEFAULT 0,
                draws INTEGER DEFAULT 0,
                total_points INTEGER DEFAULT 0,
                competitions_count INTEGER DEFAULT 0,
                registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                notifications_enabled INTEGER DEFAULT 1
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS competitions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                sport_type TEXT NOT NULL,
                description TEXT,
                location TEXT,
                start_date TEXT NOT NULL,
                start_time TEXT NOT NULL,
                registration_deadline TEXT,
                prize_info TEXT,
                requirements TEXT,
                max_participants INTEGER DEFAULT 0,
                status TEXT DEFAULT 'upcoming',
                photo_id TEXT,
                created_by INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                bracket_generated INTEGER DEFAULT 0
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS registrations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                competition_id INTEGER NOT NULL,
                full_name TEXT NOT NULL,
                phone TEXT NOT NULL,
                registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                status TEXT DEFAULT 'active',
                UNIQUE(user_id, competition_id),
                FOREIGN KEY (user_id) REFERENCES users(telegram_id),
                FOREIGN KEY (competition_id) REFERENCES competitions(id)
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                competition_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                position INTEGER,
                points INTEGER DEFAULT 0,
                wins INTEGER DEFAULT 0,
                losses INTEGER DEFAULT 0,
                draws INTEGER DEFAULT 0,
                notes TEXT,
                entered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (competition_id) REFERENCES competitions(id),
                FOREIGN KEY (user_id) REFERENCES users(telegram_id)
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS bracket_matches (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                competition_id INTEGER NOT NULL,
                round_number INTEGER NOT NULL,
                match_number INTEGER NOT NULL,
                player1_id INTEGER,
                player2_id INTEGER,
                winner_id INTEGER,
                score TEXT,
                status TEXT DEFAULT 'pending',
                FOREIGN KEY (competition_id) REFERENCES competitions(id)
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                competition_id INTEGER NOT NULL,
                notification_type TEXT NOT NULL,
                scheduled_time TEXT NOT NULL,
                sent INTEGER DEFAULT 0,
                FOREIGN KEY (competition_id) REFERENCES competitions(id)
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS broadcast_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                admin_id INTEGER,
                message TEXT,
                sent_count INTEGER DEFAULT 0,
                sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        await db.commit()


# ─── USERS ───────────────────────────────────────────────────────────────────

async def get_user(telegram_id: int):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM users WHERE telegram_id = ?", (telegram_id,)
        ) as cursor:
            return await cursor.fetchone()


async def upsert_user(telegram_id: int, username: str = None, full_name: str = None):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("""
            INSERT INTO users (telegram_id, username, full_name)
            VALUES (?, ?, ?)
            ON CONFLICT(telegram_id) DO UPDATE SET
                username = excluded.username
        """, (telegram_id, username, full_name))
        await db.commit()


async def update_user_phone(telegram_id: int, phone: str):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            "UPDATE users SET phone = ? WHERE telegram_id = ?",
            (phone, telegram_id)
        )
        await db.commit()


async def update_user_fullname(telegram_id: int, full_name: str):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            "UPDATE users SET full_name = ? WHERE telegram_id = ?",
            (full_name, telegram_id)
        )
        await db.commit()


async def get_all_users():
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM users WHERE notifications_enabled = 1"
        ) as cursor:
            return await cursor.fetchall()


async def get_all_users_count():
    async with aiosqlite.connect(DATABASE_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM users") as cursor:
            row = await cursor.fetchone()
            return row[0] if row else 0


async def get_global_leaderboard(limit: int = 20):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT telegram_id, full_name, total_points, wins, losses, draws,
                   competitions_count,
                   ROW_NUMBER() OVER (ORDER BY total_points DESC, wins DESC) as rank
            FROM users
            WHERE total_points > 0 OR wins > 0
            ORDER BY total_points DESC, wins DESC
            LIMIT ?
        """, (limit,)) as cursor:
            return await cursor.fetchall()


# ─── COMPETITIONS ─────────────────────────────────────────────────────────────

async def create_competition(data: dict) -> int:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        cursor = await db.execute("""
            INSERT INTO competitions
                (name, sport_type, description, location, start_date, start_time,
                 registration_deadline, prize_info, requirements, max_participants,
                 status, photo_id, created_by)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            data.get("name"), data.get("sport_type"), data.get("description"),
            data.get("location"), data.get("start_date"), data.get("start_time"),
            data.get("registration_deadline"), data.get("prize_info"),
            data.get("requirements"), data.get("max_participants", 0),
            data.get("status", "registration"), data.get("photo_id"),
            data.get("created_by"),
        ))
        await db.commit()
        return cursor.lastrowid


async def get_competition(comp_id: int):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM competitions WHERE id = ?", (comp_id,)
        ) as cursor:
            return await cursor.fetchone()


async def get_active_competitions():
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT * FROM competitions
            WHERE status IN ('upcoming', 'registration', 'ongoing')
            ORDER BY start_date ASC, start_time ASC
        """) as cursor:
            return await cursor.fetchall()


async def get_all_competitions():
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM competitions ORDER BY created_at DESC"
        ) as cursor:
            return await cursor.fetchall()


async def update_competition(comp_id: int, data: dict):
    fields = ", ".join(f"{k} = ?" for k in data.keys())
    values = list(data.values()) + [comp_id]
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            f"UPDATE competitions SET {fields} WHERE id = ?", values
        )
        await db.commit()


async def delete_competition(comp_id: int):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("DELETE FROM registrations WHERE competition_id = ?", (comp_id,))
        await db.execute("DELETE FROM results WHERE competition_id = ?", (comp_id,))
        await db.execute("DELETE FROM bracket_matches WHERE competition_id = ?", (comp_id,))
        await db.execute("DELETE FROM notifications WHERE competition_id = ?", (comp_id,))
        await db.execute("DELETE FROM competitions WHERE id = ?", (comp_id,))
        await db.commit()


async def get_upcoming_competitions():
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT * FROM competitions
            WHERE status IN ('upcoming', 'registration')
            ORDER BY start_date ASC, start_time ASC
        """) as cursor:
            return await cursor.fetchall()


# ─── REGISTRATIONS ───────────────────────────────────────────────────────────

async def register_participant(user_id: int, comp_id: int, full_name: str, phone: str):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        try:
            await db.execute("""
                INSERT INTO registrations (user_id, competition_id, full_name, phone)
                VALUES (?, ?, ?, ?)
            """, (user_id, comp_id, full_name, phone))
            await db.execute("""
                UPDATE users SET competitions_count = competitions_count + 1
                WHERE telegram_id = ?
            """, (user_id,))
            await db.commit()
            return True
        except aiosqlite.IntegrityError:
            return False


async def is_registered(user_id: int, comp_id: int) -> bool:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        async with db.execute("""
            SELECT id FROM registrations
            WHERE user_id = ? AND competition_id = ? AND status = 'active'
        """, (user_id, comp_id)) as cursor:
            return await cursor.fetchone() is not None


async def get_competition_participants(comp_id: int):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT r.*, u.username, u.total_points
            FROM registrations r
            LEFT JOIN users u ON r.user_id = u.telegram_id
            WHERE r.competition_id = ? AND r.status = 'active'
            ORDER BY r.registered_at ASC
        """, (comp_id,)) as cursor:
            return await cursor.fetchall()


async def get_participants_count(comp_id: int) -> int:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        async with db.execute("""
            SELECT COUNT(*) FROM registrations
            WHERE competition_id = ? AND status = 'active'
        """, (comp_id,)) as cursor:
            row = await cursor.fetchone()
            return row[0] if row else 0


async def get_user_registrations(user_id: int):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT c.*, r.registered_at as reg_date
            FROM registrations r
            JOIN competitions c ON r.competition_id = c.id
            WHERE r.user_id = ? AND r.status = 'active'
            ORDER BY c.start_date ASC
        """, (user_id,)) as cursor:
            return await cursor.fetchall()


async def remove_participant(user_id: int, comp_id: int):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("""
            UPDATE registrations SET status = 'cancelled'
            WHERE user_id = ? AND competition_id = ?
        """, (user_id, comp_id))
        await db.commit()


# ─── RESULTS ─────────────────────────────────────────────────────────────────

async def add_result(comp_id: int, user_id: int, position: int, points: int,
                     wins: int = 0, losses: int = 0, draws: int = 0, notes: str = None):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("""
            INSERT INTO results (competition_id, user_id, position, points, wins, losses, draws, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT DO NOTHING
        """, (comp_id, user_id, position, points, wins, losses, draws, notes))
        await db.execute("""
            UPDATE users SET
                total_points = total_points + ?,
                wins = wins + ?,
                losses = losses + ?,
                draws = draws + ?
            WHERE telegram_id = ?
        """, (points, wins, losses, draws, user_id))
        await db.commit()


async def get_competition_results(comp_id: int):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT r.*, u.full_name, u.username
            FROM results r
            JOIN users u ON r.user_id = u.telegram_id
            WHERE r.competition_id = ?
            ORDER BY r.position ASC, r.points DESC
        """, (comp_id,)) as cursor:
            return await cursor.fetchall()


async def get_user_results(user_id: int):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT r.*, c.name as comp_name, c.sport_type
            FROM results r
            JOIN competitions c ON r.competition_id = c.id
            WHERE r.user_id = ?
            ORDER BY r.entered_at DESC
        """, (user_id,)) as cursor:
            return await cursor.fetchall()


# ─── BRACKET ─────────────────────────────────────────────────────────────────

async def create_bracket_match(comp_id: int, round_num: int, match_num: int,
                                p1_id: int, p2_id: int):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("""
            INSERT INTO bracket_matches
                (competition_id, round_number, match_number, player1_id, player2_id)
            VALUES (?, ?, ?, ?, ?)
        """, (comp_id, round_num, match_num, p1_id, p2_id))
        await db.commit()


async def get_bracket(comp_id: int):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT bm.*,
                u1.full_name as p1_name,
                u2.full_name as p2_name,
                uw.full_name as winner_name
            FROM bracket_matches bm
            LEFT JOIN users u1 ON bm.player1_id = u1.telegram_id
            LEFT JOIN users u2 ON bm.player2_id = u2.telegram_id
            LEFT JOIN users uw ON bm.winner_id = uw.telegram_id
            WHERE bm.competition_id = ?
            ORDER BY bm.round_number ASC, bm.match_number ASC
        """, (comp_id,)) as cursor:
            return await cursor.fetchall()


async def update_match_result(match_id: int, winner_id: int, score: str):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("""
            UPDATE bracket_matches
            SET winner_id = ?, score = ?, status = 'completed'
            WHERE id = ?
        """, (winner_id, score, match_id))
        await db.commit()


async def get_match(match_id: int):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM bracket_matches WHERE id = ?", (match_id,)
        ) as cursor:
            return await cursor.fetchone()


# ─── NOTIFICATIONS ───────────────────────────────────────────────────────────

async def add_notification(comp_id: int, notif_type: str, scheduled_time: str):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("""
            INSERT INTO notifications (competition_id, notification_type, scheduled_time)
            VALUES (?, ?, ?)
        """, (comp_id, notif_type, scheduled_time))
        await db.commit()


async def get_pending_notifications():
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT n.*, c.name as comp_name, c.location, c.sport_type
            FROM notifications n
            JOIN competitions c ON n.competition_id = c.id
            WHERE n.sent = 0 AND n.scheduled_time <= datetime('now', '+5 minutes')
            AND c.status NOT IN ('cancelled', 'finished')
        """) as cursor:
            return await cursor.fetchall()


async def mark_notification_sent(notif_id: int):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            "UPDATE notifications SET sent = 1 WHERE id = ?", (notif_id,)
        )
        await db.commit()


# ─── STATS ───────────────────────────────────────────────────────────────────

async def get_stats():
    async with aiosqlite.connect(DATABASE_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM users") as cur:
            total_users = (await cur.fetchone())[0]
        async with db.execute("SELECT COUNT(*) FROM competitions") as cur:
            total_comps = (await cur.fetchone())[0]
        async with db.execute(
            "SELECT COUNT(*) FROM competitions WHERE status = 'ongoing'"
        ) as cur:
            active_comps = (await cur.fetchone())[0]
        async with db.execute("SELECT COUNT(*) FROM registrations WHERE status='active'") as cur:
            total_regs = (await cur.fetchone())[0]
    return {
        "total_users": total_users,
        "total_comps": total_comps,
        "active_comps": active_comps,
        "total_regs": total_regs,
    }
