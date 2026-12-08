"""Premium Telegram HTML карточки."""

from __future__ import annotations

import html as html_lib
from datetime import datetime
from typing import Any

import storage
from stats import metrics_from_session, ranked_workers, session_metrics, worker_stats
from texts import BRAND, BTN_PICK_ZONE, BTN_START_MOVE, BTN_TRIP
from time_util import (
    display_now,
    ensure_aware,
    fmt_distance_m,
    fmt_duration,
    fmt_duration_short,
    fmt_elapsed,
    fmt_hm,
    now_dt,
)

_live_i = 0


def he(text: object) -> str:
    return html_lib.escape(str(text or ""))


def sep(char: str = "─", width: int = 26) -> str:
    return char * width


def banner(title: str, *, icon: str = "📦", width: int = 26) -> str:
    line = sep("═", width)
    return f"{line}\n{icon}  <b>{he(title)}</b>\n{line}"


def glow_bar(pct: int, width: int = 14) -> str:
    pct = max(0, min(100, int(pct)))
    filled = min(width, int(round(width * pct / 100)))
    return "▰" * filled + "▱" * (width - filled)


def rank_badge(i: int) -> str:
    if i == 1:
        return "🥇"
    if i == 2:
        return "🥈"
    if i == 3:
        return "🥉"
    return f"#{i:02d}"


def live_pulse() -> str:
    global _live_i
    _live_i += 1
    return "🔴" if _live_i % 2 else "⚫"


def metric_card(icon: str, title: str, value: str, *, bar_pct: int | None = None) -> str:
    lines = [f"{icon}  <b>{he(title)}</b>", f"    <code>{he(value)}</code>"]
    if bar_pct is not None:
        lines.append(f"    <code>{glow_bar(bar_pct, 12)}</code>  <b>{bar_pct}%</b>")
    return "\n".join(lines)


def main_hint_card(*, name: str, user_id: int) -> str:
    active = storage.has_user_session(user_id)
    live_note = ""
    if active:
        live_note = (
            f"\n{sep('·')}\n"
            "🟢  <b>Ваш процесс активен</b>\n"
            f"{sep('·')}\n\n"
        )
    return (
        f"{banner(BRAND, icon='👷')}\n\n"
        f"👋  <b>{he(name)}</b>\n"
        f"<i>Каждый сотрудник работает самостоятельно</i>\n"
        f"{live_note}"
        "┏━━━━━━━━━━━━━━━━━━━━━━━━┓\n"
        f"┃  1️⃣  <b>{he(BTN_START_MOVE)}</b> — начать работу\n"
        f"┃  2️⃣  <b>{he(BTN_TRIP)}</b> → груз до зоны (QR/зона)\n"
        f"┃  3️⃣  До следующего рейса — <b>отдых</b> и <b>порожний</b> ход авто\n"
        f"┃  4️⃣  <b>🏁 Завершить</b>\n"
        "┗━━━━━━━━━━━━━━━━━━━━━━━━┛\n\n"
        "<i>📊 Подробная статистика — в LIVE-панели админа</i>\n\n"
        f"<i>🕐 {he(display_now())}</i>"
    )


def session_started_card(*, name: str, session_id: int) -> str:
    return (
        f"{banner('РАБОТА НАЧАТА', icon='✅')}\n\n"
        f"👤  <b>{he(name)}</b>\n"
        f"🪪  Сессия <code>#{session_id}</code>\n\n"
        f"Теперь нажмите <b>{he(BTN_TRIP)}</b> и идите в зону."
    )


def group_live_card(*, now: datetime | None = None, empty: bool = False) -> str:
    now = ensure_aware(now or now_dt())
    users = storage.active_users()
    if empty or not users:
        return (
            f"{banner('OMBOR LIVE', icon='📊')}\n\n"
            "<i>Пока нет активных сотрудников</i>\n\n"
            f"▶️  В личке <b>{he(BTN_START_MOVE)}</b>\n\n"
            f"<i>🕐 {he(display_now())}</i>"
        )

    m = session_metrics(now)
    pulse = live_pulse()
    lines = [
        banner("OMBOR LIVE", icon=pulse),
        "",
        f"👥  <b>{m.headcount}</b> человек работают"
        f"  ·  📦 <b>{m.total_trips}</b> рейсов"
        f"  ·  📏 <b>{fmt_distance_m(m.total_distance)}</b>",
    ]
    if m.open_trips:
        lines.append(f"<i>🔄 Открытых рейсов: {m.open_trips}</i>")

    ranked = ranked_workers()
    if ranked:
        lines.extend(["", "🏆  <b>РАСПРЕДЕЛЕНИЕ РЕЙСОВ</b>", "<code>╭──────────────────────────╮</code>"])
        for i, p in enumerate(ranked, 1):
            ws = worker_stats(p["user_id"])
            s = storage.get_session(p["user_id"])
            open_mark = " 🚛" if s and s.get("active_trip") else ""
            lines.append(
                f"<code>│</code> {rank_badge(i)}  <b>{he(p['full_name'])}</b>{open_mark}\n"
                f"<code>│</code>     📦 <b>{ws['count']}</b> рейсов"
                f"  ·  📏 {fmt_distance_m(ws['total_distance'])}"
                f"  ·  ⏱ {fmt_elapsed(p['join_time'], now)}"
            )
        lines.append("<code>╰──────────────────────────╯</code>")

    proc_pct = min(100, m.process_sec // 36) if m.process_sec else 0
    lines.extend(
        [
            "",
            f"⏳  <b>Самая долгая работа</b>  {fmt_duration(m.process_sec)}",
            f"<code>{glow_bar(proc_pct, 16)}</code>",
            "",
            sep(),
            f"<i>🕐 {he(display_now())}  ·  {pulse} <b>LIVE</b></i>",
        ]
    )
    return "\n".join(lines)


def trip_complete_card(
    *,
    zone_name: str,
    distance_meter: int,
    duration_sec: int,
    worker_name: str,
    leg_meter: int | None = None,
    horizontal_meter: int | None = None,
) -> str:
    leg = leg_meter if leg_meter is not None else distance_meter
    dist_line = f"📏  С грузом до зоны: <b>{leg} m</b>"
    if horizontal_meter is not None and horizontal_meter != leg:
        dist_line += f"\n    <i>Гориз. {horizontal_meter} m</i>"
    return (
        f"{banner('РЕЙС ЗАВЕРШЁН', icon='✅')}\n\n"
        f"👤  <b>{he(worker_name)}</b>\n"
        f"📦  <b>{he(zone_name)}</b> — груз поставлен\n"
        f"{dist_line}\n"
        f"⏱  Время рейса: <b>{fmt_duration_short(duration_sec)}</b>\n\n"
        f"<i>До следующего {he(BTN_TRIP)} — отдых и порожний ход "
        f"считаются автоматически</i>\n\n"
        f"<code>{glow_bar(min(100, duration_sec), 12)}</code>"
    )


def zones_list_card(*, bot_username: str) -> str:
    lines = [banner("QR ЗОНЫ", icon="📦"), ""]
    for code, z in storage.ZONES.items():
        link = (
            f"https://t.me/{bot_username}?start=zone_{code}"
            if bot_username
            else f"/start zone_{code}"
        )
        from zones_config import zone_leg_meter

        leg = zone_leg_meter(z)
        lines.append(
            f"▸  <b>{he(z['zone_name'])}</b>  <code>{he(code)}</code>\n"
            f"    📏 с грузом <b>{leg}m</b>\n"
            f"    <code>{he(link)}</code>\n"
        )
    lines.append(f"\n<i>🕐 {he(display_now())}</i>")
    return "\n".join(lines)


def final_report_card(
    sess: dict[str, Any], *, finished_at: datetime | None = None
) -> str:
    finished_at = finished_at or now_dt()
    m = metrics_from_session(sess, finished_at)

    lines = [
        f"{banner('ИТОГОВЫЙ ОТЧЁТ', icon='📊', width=28)}\n",
        f"👤  <b>{he(sess['full_name'])}</b>\n"
        f"🪪  <code>#{sess.get('id', '—')}</code>  ·  "
        f"🕒  {fmt_hm(sess['start_time'])}\n",
        metric_card("⏱", "Рабочее время", fmt_duration(m.process_sec)),
        "",
        metric_card("📦", "Рейсы", str(m.total_trips), bar_pct=min(100, m.total_trips * 8)),
        "",
        metric_card(
            "📏",
            "Дистанция с грузом",
            fmt_distance_m(storage.total_loaded_distance(sess)),
        ),
        "",
        metric_card(
            "🚶",
            "Порожняя дистанция",
            fmt_distance_m(int(sess.get("empty_distance_meter", 0))),
        ),
        "",
        metric_card(
            "☕",
            "Отдых (между рейсами)",
            fmt_duration(storage.total_break_sec(sess)),
        ),
        "",
        "📦  <b>РЕЙСЫ (с грузом)</b>",
        "<code>╭──────────────────────────╮</code>",
    ]

    trips = sess.get("trips") or []
    if not trips:
        lines.append("<code>│</code>  <i>Рейсов нет</i>")
    else:
        for i, t in enumerate(trips, 1):
            leg = t.get("leg_meter", t.get("distance_meter", 0))
            lines.append(
                f"<code>│</code> {i}.  <b>{he(t['zone_name'])}</b>  ·  "
                f"<b>{leg}m</b>  ·  ⏱ {fmt_duration_short(t['duration_sec'])}"
            )
    lines.append("<code>╰──────────────────────────╯</code>")

    empty_segs = sess.get("empty_segments") or []
    if empty_segs:
        lines.extend(["", "🚶  <b>ПОРОЖНИЙ ХОД</b>", "<code>╭──────────────────────────╮</code>"])
        for i, seg in enumerate(empty_segs, 1):
            lines.append(
                f"<code>│</code> {i}.  {he(seg.get('from_zone_name', seg.get('from_zone')))} "
                f"→ забор груза  ·  <b>{seg['meter']}m</b>"
            )
        lines.append("<code>╰──────────────────────────╯</code>")

    lines.extend(
        [
            "",
            sep(),
            "",
            "✨  <b>РАБОТА УСПЕШНО ЗАВЕРШЕНА</b>  ✨",
        ]
    )
    return "\n".join(lines)


def group_carrying_started(*, name: str, tg_id: int | None = None) -> str:
    from employee_registry import is_female_employee

    verb = (
        "начала перевозить груз"
        if is_female_employee(tg_id, name)
        else "начал перевозить груз"
    )
    return f"🚛  <b>{he(name)}</b> {verb}"


def group_carrying_stopped(*, name: str, tg_id: int | None = None) -> str:
    from employee_registry import is_female_employee

    verb = (
        "закончила перевозить груз"
        if is_female_employee(tg_id, name)
        else "закончил перевозить груз"
    )
    return f"🏁  <b>{he(name)}</b> {verb}"
