import asyncio
import json
import logging
import os
import subprocess
import time

from pyrogram import Client, filters
from pyrogram.errors import UserAlreadyParticipant
from pyrogram.handlers import MessageHandler
from pytgcalls import PyTgCalls
from pytgcalls.types import MediaStream

import config

log = logging.getLogger("cherryVc.session")
SILENCE = "silence.mp3"
WATCH_FILE = "watch.json"


def _load_watch() -> set:
    try:
        with open(WATCH_FILE) as f:
            return set(json.load(f))
    except Exception:
        return set()


def _save_watch(w: set):
    with open(WATCH_FILE, "w") as f:
        json.dump(list(w), f)


def ensure_silence():
    """6 ghante ki silent audio banata hai (VC mein 'zinda' rehne ke liye)."""
    if os.path.exists(SILENCE):
        return
    subprocess.run(
        ["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=8000:cl=mono",
         "-t", "21600", "-c:a", "libmp3lame", "-b:a", "8k", SILENCE],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )


def _stream():
    return MediaStream(SILENCE, video_flags=MediaStream.Flags.IGNORE)


class Userbot:
    def __init__(self, idx: int, string: str, on_start=None):
        self.idx = idx
        self.on_start = on_start
        self.client = Client(
            f"cherry_{idx}", api_id=config.API_ID, api_hash=config.API_HASH,
            session_string=string, in_memory=True,
        )
        self.call = PyTgCalls(self.client)
        self.vcs: set[int] = set()
        self.ok = False
        self.name = f"Session {idx}"
        self._hook_stream_end()
        self.client.add_handler(MessageHandler(self._vc_start, filters.video_chat_started))
        self.client.add_handler(MessageHandler(self._vc_end, filters.video_chat_ended))

    async def _vc_start(self, _, m):
        if self.on_start:
            await self.on_start(m.chat.id)

    async def _vc_end(self, _, m):
        self.vcs.discard(m.chat.id)

    def _hook_stream_end(self):
        # Audio khatam ho to dobara play (filter ke bina, type check se)
        async def _ended(_, update):
            try:
                if type(update).__name__ not in ("StreamEnded", "StreamAudioEnded", "StreamVideoEnded"):
                    return
                cid = getattr(update, "chat_id", None)
                if cid in self.vcs:
                    await self.call.play(cid, _stream())
            except Exception as e:
                log.warning("replay fail: %s", e)

        try:
            self.call.on_update()(_ended)
        except Exception as e:
            log.warning("stream_end hook skip: %s", e)

    async def start(self):
        await self.client.start()
        await self.call.start()
        me = await self.client.get_me()
        self.name = f"@{me.username}" if me.username else me.first_name
        try:  # peer cache bharne ke liye (chat id se kaam karne ko)
            async for _ in self.client.get_dialogs(limit=200):
                pass
        except Exception:
            pass
        self.ok = True
        log.info("Session %s ready: %s", self.idx, self.name)

    async def resolve(self, target):
        if isinstance(target, int):
            return target
        chat = await self.client.get_chat(target)
        return chat.id

    def _tag(self, ok: bool, msg: str) -> str:
        return f"#{self.idx} {'✅' if ok else '❌'} {msg}"

    async def join_chat(self, target):
        try:
            if isinstance(target, int):
                chat = await self.client.get_chat(target)
                return self._tag(True, f"Already member: {chat.title}")
            chat = await self.client.join_chat(target)
            return self._tag(True, f"Joined: {chat.title}")
        except UserAlreadyParticipant:
            return self._tag(True, "Already member")
        except Exception as e:
            return self._tag(False, type(e).__name__)

    async def leave_chat(self, target):
        try:
            cid = await self.resolve(target)
            if cid in self.vcs:
                try:
                    await self.call.leave_call(cid)
                except Exception:
                    pass
                self.vcs.discard(cid)
            await self.client.leave_chat(cid)
            return self._tag(True, "Group leave kiya")
        except Exception as e:
            return self._tag(False, type(e).__name__)

    async def join_vc(self, target):
        try:
            cid = await self.resolve(target)
            await self.call.play(cid, _stream())
            self.vcs.add(cid)
            return self._tag(True, "VC joined")
        except Exception as e:
            return self._tag(False, f"{type(e).__name__} (VC on hai? session group mein hai?)")

    async def leave_vc(self, target):
        try:
            cid = await self.resolve(target)
            await self.call.leave_call(cid)
            self.vcs.discard(cid)
            return self._tag(True, "VC leave kiya")
        except Exception as e:
            return self._tag(False, type(e).__name__)


class Pool:
    def __init__(self, strings):
        self.watch = _load_watch()
        self.notify = None  # main.py set karega
        self._last = {}
        self.users = [Userbot(i + 1, s, self._vc_started) for i, s in enumerate(strings)]

    async def _vc_started(self, chat_id: int):
        if chat_id not in self.watch:
            return
        now = time.time()
        if now - self._last.get(chat_id, 0) < 15:  # duplicate event rokne ke liye
            return
        self._last[chat_id] = now
        await asyncio.sleep(2)
        res = await self.joinvc_all(chat_id)
        if self.notify:
            try:
                await self.notify(f"🔔 **Auto Trigger** `{chat_id}`\n" + "\n".join(res))
            except Exception:
                pass

    async def add_watch(self, target):
        for u in self.alive():
            try:
                cid = await u.resolve(target)
                break
            except Exception:
                continue
        else:
            return None
        self.watch.add(cid)
        _save_watch(self.watch)
        return cid

    async def remove_watch(self, target):
        for u in self.alive():
            try:
                cid = await u.resolve(target)
                break
            except Exception:
                continue
        else:
            return None
        self.watch.discard(cid)
        _save_watch(self.watch)
        return cid

    async def start(self):
        async def _s(u):
            try:
                await u.start()
            except Exception as e:
                log.error("Session %s start fail: %s", u.idx, e)
        await asyncio.gather(*(_s(u) for u in self.users))

    def alive(self):
        return [u for u in self.users if u.ok]

    async def _all(self, fn: str, target):
        users = self.alive()
        if not users:
            return ["❌ Koi session active nahi hai."]
        return await asyncio.gather(*(getattr(u, fn)(target) for u in users))

    async def join_all(self, t):
        return await self._all("join_chat", t)

    async def leave_all(self, t):
        return await self._all("leave_chat", t)

    async def joinvc_all(self, t):
        return await self._all("join_vc", t)

    async def leavevc_all(self, t):
        return await self._all("leave_vc", t)
        
