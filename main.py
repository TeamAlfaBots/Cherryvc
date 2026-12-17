import asyncio
import json
import logging
import os

from aiohttp import ClientSession, ClientTimeout, web
from pyrogram import Client, filters, idle
from pyrogram.errors import MessageNotModified
from pyrogram.types import InlineKeyboardButton as B, InlineKeyboardMarkup as M

import config
from session import Pool, ensure_silence

logging.basicConfig(level=logging.INFO)

bot = Client("cherryVc", api_id=config.API_ID, api_hash=config.API_HASH,
             bot_token=config.BOT_TOKEN, in_memory=True)
pool = Pool(config.SESSIONS)

# ---------------- Sudo storage ----------------
SUDO_FILE = "sudo.json"


def load_sudo() -> set:
    try:
        with open(SUDO_FILE) as f:
            return set(json.load(f))
    except Exception:
        return set()


def save_sudo(s: set):
    with open(SUDO_FILE, "w") as f:
        json.dump(list(s), f)


SUDO = load_sudo()


def is_sudo(uid: int) -> bool:
    return uid == config.OWNER_ID or uid in SUDO


def sudo_only(fn):
    async def w(c, m):
        uid = m.from_user.id if m.from_user else 0
        if not is_sudo(uid):
            logging.info("Denied /%s from %s", m.command[0], uid)
            return await m.reply_text(
                f"❌ Ye command sirf owner ya sudo users ke liye hai.\nTumhari ID: `{uid}`")
        logging.info("/%s by %s", m.command[0], uid)
        try:
            await fn(c, m)
        except Exception as e:
            logging.exception("Command error")
            await m.reply_text(f"⚠️ Error: `{type(e).__name__}: {str(e)[:150]}`")
    return w


ASSETS = "assets"


def find_track(name: str):
    name = os.path.basename(name)  # path traversal se bachav
    exts = ("", ".mp3", ".m4a", ".ogg", ".wav", ".opus", ".flac", ".aac", ".webm")
    for ext in exts:
        p = os.path.join(ASSETS, name + ext)
        if os.path.isfile(p):
            return p
    return None


def list_tracks():
    try:
        return sorted(f for f in os.listdir(ASSETS) if not f.startswith("."))
    except Exception:
        return []


# ---------------- Texts & keyboards ----------------
HOME = ("🍒 **Welcome {name}!**\n\n"
        "Main **cherryVc** hoon — apne personal group ke VC ko hamesha ON rakhne wala bot.\n"
        "5 session ID VC mein active rehte hain.\n\n"
        "Neeche buttons se help dekho 👇")

HELP = "📖 **Help & Commands**\n\nKoi menu chuno:"

TRIGGER = ("⚡ **Trigger Menu**\n\n"
           "`/join <group link>` — 5 sessions group join karenge\n"
           "`/joinvc <group link / chat id>` — 5 sessions VC join karenge\n"
           "`/autotrigger <group link / chat id>` — VC on hote hi 5 sessions auto join\n"
           "`/untrigger <group link / chat id>` — auto trigger band")

LEAVE = ("🚪 **Leave Menu**\n\n"
         "`/leave <group link / chat id>` — sab sessions group leave karenge\n"
         "`/vcleave <group link / chat id>` — sab sessions VC leave karenge")

SUDO_T = ("👑 **Sudo Menu** (Owner/Sudo only)\n\n"
          "`/adsudo <reply / user id>` — sudo add\n"
          "`/rmsudo <reply / user id>` — sudo remove")

STREAM_T = ("🎵 **Stream Menu**\n\n"
            "`/stream <track> <chat id / link> <session no>`\n"
            "Example: `/stream s1 -1001234567890 2`\n"
            "assets folder ki `s1.mp3` sirf **session 2** se VC mein play hogi.\n\n"
            "`/stopstream <chat id / link> <session no>` — stream band, session VC mein silent rahega")

ACTIVE_T = "📊 **Active Menu**\n\n`/active` — kitne sessions active hain dikhayega"


def home_kb():
    return M([
        [B("Support", url=config.SUPPORT_LINK), B("Update", url=config.UPDATE_LINK)],
        [B("Help & Commands", callback_data="help")],
        [B("Owner", url=config.OWNER_LINK), B("Developer", url=config.DEVELOPER_LINK)],
    ])


def help_kb():
    return M([
        [B("Trigger", callback_data="trigger"), B("Leave", callback_data="leave")],
        [B("Sudo", callback_data="sudo"), B("Active", callback_data="active")],
        [B("Stream", callback_data="stream")],
        [B("⬅ Back", callback_data="home"), B("Close", callback_data="close")],
    ])


def sub_kb():
    return M([[B("⬅ Back", callback_data="help"), B("Close", callback_data="close")]])


PAGES = {
    "home": (HOME, home_kb),
    "help": (HELP, help_kb),
    "trigger": (TRIGGER, sub_kb),
    "leave": (LEAVE, sub_kb),
    "sudo": (SUDO_T, sub_kb),
    "active": (ACTIVE_T, sub_kb),
    "stream": (STREAM_T, sub_kb),
}


# ---------------- Handlers ----------------
@bot.on_message(filters.command("start"))
async def start(_, m):
    cap = HOME.format(name=m.from_user.first_name if m.from_user else "")
    if config.START_IMG:
        await m.reply_photo(config.START_IMG, caption=cap, reply_markup=home_kb())
    else:
        await m.reply_text(cap, reply_markup=home_kb())


@bot.on_callback_query()
async def callbacks(_, q):
    d = q.data
    if d == "close":
        return await q.message.delete()
    if d not in PAGES:
        return await q.answer()
    text, kb = PAGES[d]
    text = text.format(name=q.from_user.first_name) if d == "home" else text
    try:
        if q.message.photo:
            await q.message.edit_caption(text, reply_markup=kb())
        else:
            await q.message.edit_text(text, reply_markup=kb())
    except MessageNotModified:
        pass
    await q.answer()


def parse_target(m):
    t = m.command[1].strip()
    return int(t) if t.lstrip("-").isdigit() else t


async def run(m, fn, working):
    if len(m.command) < 2:
        return await m.reply_text(f"Usage: `/{m.command[0]} <group link / chat id>`")
    msg = await m.reply_text(working)
    res = await fn(parse_target(m))
    await msg.edit_text("\n".join(res))


@bot.on_message(filters.command("join"))
@sudo_only
async def join_cmd(_, m):
    await run(m, pool.join_all, "⏳ Sessions group join kar rahe hain...")


@bot.on_message(filters.command("joinvc"))
@sudo_only
async def joinvc_cmd(_, m):
    await run(m, pool.joinvc_all, "⏳ Sessions VC join kar rahe hain...")


def pick_session(m, idx: int):
    if not idx.isdigit() or not (1 <= int(idx) <= len(pool.users)):
        return None, f"❌ Session no 1 se {len(pool.users)} ke beech do."
    u = pool.users[int(idx) - 1]
    if not u.ok:
        return None, f"❌ Session #{u.idx} active nahi hai."
    return u, None


@bot.on_message(filters.command(["stream", "stram"]))
@sudo_only
async def stream_cmd(_, m):
    if len(m.command) < 4:
        tr = ", ".join(list_tracks()) or "(assets khali hai)"
        return await m.reply_text(
            "Usage: `/stream <track> <chat id / link> <session no>`\n"
            "Example: `/stream s1 -1001234567890 2`\n\n"
            f"Tracks: {tr}")
    track, target, idx = m.command[1], m.command[2], m.command[3]
    path = find_track(track)
    if not path:
        return await m.reply_text(f"❌ `{track}` assets mein nahi mila.\nTracks: " + (", ".join(list_tracks()) or "koi nahi"))
    u, err = pick_session(m, idx)
    if err:
        return await m.reply_text(err)
    target = int(target) if target.lstrip("-").isdigit() else target
    msg = await m.reply_text(f"⏳ Session #{u.idx} se `{os.path.basename(path)}` play ho raha hai...")
    try:
        res = await asyncio.wait_for(u.stream(target, path), 25)
    except asyncio.TimeoutError:
        res = u._tag(False, "Timeout (25s)")
    await msg.edit_text(res)


@bot.on_message(filters.command("stopstream"))
@sudo_only
async def stopstream_cmd(_, m):
    if len(m.command) < 3:
        return await m.reply_text("Usage: `/stopstream <chat id / link> <session no>`")
    u, err = pick_session(m, m.command[2])
    if err:
        return await m.reply_text(err)
    t = m.command[1]
    t = int(t) if t.lstrip("-").isdigit() else t
    res = await u.join_vc(t)  # silent audio par wapas
    await m.reply_text(res.replace("VC joined", "Stream band, silent mode"))


@bot.on_message(filters.command("autotrigger"))
@sudo_only
async def autotrigger_cmd(_, m):
    if len(m.command) < 2:
        return await m.reply_text("Usage: `/autotrigger <group link / chat id>`")
    cid = await pool.add_watch(parse_target(m))
    if cid is None:
        return await m.reply_text("❌ Group nahi mila. Sessions group mein hone chahiye.")
    await m.reply_text(f"✅ Auto trigger ON: `{cid}`\nVC start hote hi (ya VC pehle se ON hai to ~5 sec mein) 5 sessions join ho jayenge.")


@bot.on_message(filters.command("untrigger"))
@sudo_only
async def untrigger_cmd(_, m):
    if len(m.command) < 2:
        return await m.reply_text("Usage: `/untrigger <group link / chat id>`")
    cid = await pool.remove_watch(parse_target(m))
    if cid is None:
        return await m.reply_text("❌ Group nahi mila.")
    await m.reply_text(f"✅ Auto trigger OFF: `{cid}`")


@bot.on_message(filters.command("leave"))
@sudo_only
async def leave_cmd(_, m):
    await run(m, pool.leave_all, "⏳ Sessions group leave kar rahe hain...")


@bot.on_message(filters.command("vcleave"))
@sudo_only
async def vcleave_cmd(_, m):
    await run(m, pool.leavevc_all, "⏳ Sessions VC leave kar rahe hain...")


@bot.on_message(filters.command("active"))
@sudo_only
async def active_cmd(_, m):
    lines = [f"📊 **Sessions:** {len(pool.alive())}/{len(pool.users)} active",
             f"🔔 Auto trigger groups: {len(pool.watch)}\n"]
    ids = [u.uid for u in pool.alive()]
    if len(set(ids)) < len(ids):
        lines.append("⚠️ Kuch sessions ek hi account ke hain! 5 alag account ki string session chahiye.\n")
    for u in pool.users:
        st = "🟢" if u.ok else "🔴"
        lines.append(f"{st} #{u.idx} {u.name} — VC: {len(u.vcs)}")
    await m.reply_text("\n".join(lines))


def get_uid(m):
    if m.reply_to_message and m.reply_to_message.from_user:
        return m.reply_to_message.from_user.id
    if len(m.command) > 1 and m.command[1].lstrip("-").isdigit():
        return int(m.command[1])
    return None


@bot.on_message(filters.command("adsudo"))
async def adsudo(_, m):
    if not m.from_user or m.from_user.id != config.OWNER_ID:
        return await m.reply_text("❌ Sirf owner sudo add kar sakta hai.")
    uid = get_uid(m)
    if not uid:
        return await m.reply_text("Usage: reply karo ya `/adsudo <user id>`")
    SUDO.add(uid)
    save_sudo(SUDO)
    await m.reply_text(f"✅ `{uid}` ab sudo hai.")


@bot.on_message(filters.command("rmsudo"))
async def rmsudo(_, m):
    if not m.from_user or m.from_user.id != config.OWNER_ID:
        return await m.reply_text("❌ Sirf owner sudo remove kar sakta hai.")
    uid = get_uid(m)
    if not uid:
        return await m.reply_text("Usage: reply karo ya `/rmsudo <user id>`")
    SUDO.discard(uid)
    save_sudo(SUDO)
    await m.reply_text(f"✅ `{uid}` sudo se hata diya.")


# ---------------- Keep-alive / Ping system ----------------
async def _pong(_):
    return web.Response(text="🍒 cherryVc is alive")


async def start_web():
    app = web.Application()
    app.router.add_get("/", _pong)
    app.router.add_get("/ping", _pong)
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", config.PORT).start()
    logging.info("Ping server port %s par chal raha hai", config.PORT)
    return runner


async def self_ping():
    """Har PING_INTERVAL second par apne hi URL ko ping karta hai."""
    if not config.PING_URL:
        logging.warning("PING_URL / RENDER_EXTERNAL_URL set nahi hai - self ping band")
        return
    url = config.PING_URL.rstrip("/") + "/ping"
    async with ClientSession(timeout=ClientTimeout(total=20)) as s:
        while True:
            await asyncio.sleep(config.PING_INTERVAL)
            try:
                async with s.get(url) as r:
                    logging.info("Self ping %s -> %s", url, r.status)
            except Exception as e:
                logging.warning("Self ping fail: %s", e)


async def main():
    runner = await start_web()  # pehle port khulna chahiye (Render)
    await asyncio.get_event_loop().run_in_executor(None, ensure_silence)
    ping_task = asyncio.create_task(self_ping())
    await bot.start()
    async def _notify(text):
        if config.OWNER_ID:
            await bot.send_message(config.OWNER_ID, text)
    pool.notify = _notify
    await pool.start()
    logging.info("cherryVc started")
    await idle()
    ping_task.cancel()
    await runner.cleanup()


if __name__ == "__main__":
    asyncio.get_event_loop().run_until_complete(main())
  
