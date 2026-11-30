from config import SPORT_TYPES, COMPETITION_STATUS
import math


def get_sport_label(key: str) -> str:
    return SPORT_TYPES.get(key, "🏅 Boshqa")


def get_status_label(key: str) -> str:
    return COMPETITION_STATUS.get(key, key)


def format_competition(comp, participants_count: int = 0) -> str:
    sport = get_sport_label(comp["sport_type"])
    status = get_status_label(comp["status"])

    text = (
        f"🏆 <b>{comp['name']}</b>\n\n"
        f"🏅 <b>Sport turi:</b> {sport}\n"
        f"📅 <b>Sana:</b> {comp['start_date']}\n"
        f"🕐 <b>Vaqt:</b> {comp['start_time']}\n"
        f"📍 <b>Manzil:</b> {comp['location'] or 'Belgilanmagan'}\n"
        f"🔄 <b>Holat:</b> {status}\n"
    )

    if comp["registration_deadline"]:
        text += f"⏰ <b>Ro'yxatdan o'tish muddati:</b> {comp['registration_deadline']}\n"

    if comp["prize_info"]:
        text += f"\n🥇 <b>Sovrinlar:</b>\n{comp['prize_info']}\n"

    if comp["requirements"]:
        text += f"\n📋 <b>Talablar:</b>\n{comp['requirements']}\n"

    if comp["description"]:
        text += f"\n📝 <b>Ta'rif:</b>\n{comp['description']}\n"

    if comp["max_participants"] and comp["max_participants"] > 0:
        text += f"\n👥 <b>Qatnashchilar:</b> {participants_count}/{comp['max_participants']}\n"
    else:
        text += f"\n👥 <b>Qatnashchilar:</b> {participants_count} kishi\n"

    return text


def format_profile(user, rank: int = None) -> str:
    name = user["full_name"] or "Noma'lum"
    username = f"@{user['username']}" if user["username"] else "—"

    text = (
        f"👤 <b>Mening profilim</b>\n\n"
        f"📛 <b>Ism:</b> {name}\n"
        f"🔗 <b>Username:</b> {username}\n"
        f"📱 <b>Telefon:</b> {user['phone'] or 'Kiritilmagan'}\n\n"
        f"📊 <b>Statistika:</b>\n"
        f"🏆 <b>Musobaqalar:</b> {user['competitions_count']}\n"
        f"🥇 <b>G'alabalar:</b> {user['wins']}\n"
        f"❌ <b>Mag'lubiyatlar:</b> {user['losses']}\n"
        f"🤝 <b>Duranglar:</b> {user['draws']}\n"
        f"⭐ <b>Umumiy ball:</b> {user['total_points']}\n"
    )
    if rank:
        text += f"🏅 <b>Reytingdagi o'rin:</b> #{rank}\n"
    return text


def format_leaderboard(users) -> str:
    if not users:
        return "🏆 <b>Yetakchilar ro'yxati</b>\n\nHali ma'lumot yo'q."

    medals = {1: "🥇", 2: "🥈", 3: "🥉"}
    text = "🏆 <b>Yetakchilar ro'yxati</b>\n\n"

    for i, user in enumerate(users, 1):
        medal = medals.get(i, f"{i}.")
        name = user["full_name"] or "Noma'lum"
        text += (
            f"{medal} <b>{name}</b>\n"
            f"   ⭐ {user['total_points']} ball  "
            f"🥇 {user['wins']}G  ❌ {user['losses']}M\n\n"
        )
    return text


def format_results(results, comp_name: str) -> str:
    if not results:
        return f"📊 <b>{comp_name}</b>\n\nNatijalar hali kiritilmagan."

    medals = {1: "🥇", 2: "🥈", 3: "🥉"}
    text = f"📊 <b>{comp_name} — Natijalar</b>\n\n"

    for r in results:
        medal = medals.get(r["position"], f"{r['position']}.")
        name = r["full_name"] or "Noma'lum"
        text += (
            f"{medal} <b>{name}</b>\n"
            f"   ⭐ {r['points']} ball  "
            f"🥇 {r['wins']}G  ❌ {r['losses']}M  🤝 {r['draws']}D\n"
        )
        if r["notes"]:
            text += f"   📝 {r['notes']}\n"
        text += "\n"
    return text


def generate_bracket(participants: list) -> list:
    """
    Single-elimination bracket generation.
    Returns list of (player1_id, player2_id) tuples for round 1.
    Shuffles participants and pairs them.
    """
    import random
    players = [p["user_id"] for p in participants]
    random.shuffle(players)

    # Pad to power of 2 with BYE (None)
    n = len(players)
    next_pow2 = 1
    while next_pow2 < n:
        next_pow2 *= 2

    while len(players) < next_pow2:
        players.append(None)

    matches = []
    for i in range(0, len(players), 2):
        matches.append((players[i], players[i + 1]))
    return matches


def total_rounds(n_players: int) -> int:
    if n_players <= 1:
        return 0
    return math.ceil(math.log2(n_players))


def format_bracket(matches, comp_name: str) -> str:
    if not matches:
        return f"🎯 <b>{comp_name} — Turnir jadvali</b>\n\nJadval hali yaratilmagan."

    text = f"🎯 <b>{comp_name} — Turnir jadvali</b>\n\n"
    current_round = None

    for m in matches:
        if m["round_number"] != current_round:
            current_round = m["round_number"]
            text += f"━━━ <b>{current_round}-bosqich</b> ━━━\n"

        p1 = m["p1_name"] or "BYE"
        p2 = m["p2_name"] or "BYE"
        status_icon = "✅" if m["status"] == "completed" else "⏳"

        if m["status"] == "completed":
            winner = m["winner_name"] or "?"
            score = m["score"] or ""
            text += f"{status_icon} {p1} vs {p2}\n   🏆 G'olib: <b>{winner}</b>"
            if score:
                text += f" ({score})"
            text += "\n\n"
        else:
            text += f"{status_icon} {p1} 🆚 {p2}\n\n"

    return text
