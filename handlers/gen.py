from telethon import errors, events, functions, types
from loguru import logger
from pathlib import Path
import asyncio
import os
import random
import re
import threading
import time

from . import dev
from .names import bot_usernames, mention_group

MODULE = "gen"

# Same GPT-2 small that ollama's mapler/gpt2 is a GGUF of, just straight from
# huggingface so we can run it inside the bot with transformers.
DEFAULT_MODEL_REPO = "openai-community/gpt2"
# the repo also ships tf/flax/onnx/rust copies, only grab what we need
DOWNLOAD_PATTERNS = [
    "config.json", "generation_config.json", "model.safetensors",
    "vocab.json", "merges.txt", "tokenizer.json", "tokenizer_config.json",
]
REQUIRED_FILES = ["config.json", "model.safetensors"]

# gpt2 is a raw completion model (no instruction tuning), so we feed it a tiny
# chat transcript and let it continue it.
PROMPT_TEMPLATE = "you: {prompt}\nthem:"
STOP = ["you:", "them:", "everyone:", "user:", "User:", "\n\n"]
GEN_KWARGS = {
    "do_sample": True,
    "temperature": 0.9,
    "top_p": 0.95,
    "repetition_penalty": 1.1,
    "max_new_tokens": 200,
}
MAX_INPUT_CHARS = 500     # keep user input short
MAX_PROMPT_TOKENS = 700   # gpt2 context is 1024, leave room for the reply
MAX_REPLY_CHARS = 1000    # telegram caps messages at 4096, no need to go near it
FALLBACK_STARTER = "hello, how are you?"

# random butt-in: reply after a random number of group messages in this range
RANDOM_MIN_DEFAULT = 50
RANDOM_MAX_DEFAULT = 200


def build_pattern(usernames):
    """/gen, /generate or /ai, optionally followed by @botname and then the
    input. /gen@someotherbot is deliberately NOT matched. Case sensitive on
    purpose: /Gen or /gen@BOTNAME are answered by help.py's weird_case_handler."""
    alt = mention_group(usernames)
    mention = rf"(?:@(?:{alt}))?" if alt else ""
    return re.compile(
        rf"^/(?P<cmd>gen|generate|ai){mention}(?:\s+(?P<args>.*))?$",
        re.DOTALL,
    )


def load_starters(config_folder):
    # read on every request so starters.txt can be edited without a restart
    path = Path(config_folder) / "starters.txt"
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    return [l.strip() for l in lines if l.strip() and not l.strip().startswith("#")]


def cut_at_stop(text):
    end = len(text)
    for s in STOP:
        i = text.find(s)
        if i != -1:
            end = min(end, i)
    return text[:end].strip()[:MAX_REPLY_CHARS]


def stream_view(raw):
    """What is safe to show of a reply that is still being written.
    Returns (text, done). Never shows a stop string: the text is cut at the
    first one (done=True, stop streaming) and a tail that could still turn into
    one ("yo" -> "you:") is held back until we know."""
    end = len(raw)
    for s in STOP:
        i = raw.find(s)
        if i != -1:
            end = min(end, i)
    hit = end < len(raw)
    if not hit:
        hold = 0
        for s in STOP:
            for n in range(min(len(s) - 1, len(raw)), 0, -1):
                if raw.endswith(s[:n]):
                    hold = max(hold, n)
                    break
        end = len(raw) - hold
    text = raw[:end].strip()
    if len(text) >= MAX_REPLY_CHARS:
        return text[:MAX_REPLY_CHARS], True
    return text, hit


async def make_debug(data, event, prompt, reply=None):
    """Debug line for the logs: who sent it, what they sent, what we answered.
    Only in dev mode, because it holds user content (and the user id/username)."""
    if not data.get("dev_mode"):
        return None
    try:
        sender = await event.get_sender()
    except Exception:
        sender = None
    username = getattr(sender, "username", None)
    who = f"{event.sender_id} (@{username})" if username else f"{event.sender_id} (no username)"
    return f"user={who} input={prompt!r} output={reply!r}".replace("`", "'")


class DraftPusher:
    """Sends one reply's text as a live draft (telegram's streamed partial
    message). There is no local rate limit: a background task sends the newest
    text as fast as telegram takes it (text that is already outdated gets
    skipped), so generation and the final reply never wait for it, not even
    when telegram answers with a flood wait. It never raises: if drafts don't
    work (failed=True) the reply just arrives in one piece like before."""

    def __init__(self, bot, chat_id):
        self.bot = bot
        self.chat_id = chat_id
        self.draft_id = random.getrandbits(62) + 1  # same id = same draft, gets animated
        self.peer = None
        self.latest = ""
        self.sent = ""
        self.wake = asyncio.Event()
        self.task = None
        self.blocked_until = 0.0
        self.failed = False
        self.closed = False

    async def update(self, text):
        self.latest = text
        if self.task is None:
            self.task = asyncio.create_task(self._run())
        self.wake.set()

    async def _run(self):
        while not (self.failed or self.closed):
            await self.wake.wait()
            self.wake.clear()
            text = self.latest
            if self.closed or not text or text == self.sent or time.monotonic() < self.blocked_until:
                continue
            try:
                if self.peer is None:
                    self.peer = await self.bot.get_input_entity(self.chat_id)
                await self.bot(functions.messages.SetTypingRequest(
                    peer=self.peer,
                    action=types.SendMessageTextDraftAction(
                        random_id=self.draft_id,
                        text=types.TextWithEntities(text=text, entities=[]),
                    ),
                ))
                self.sent = text
            except errors.FloodWaitError as e:
                self.blocked_until = time.monotonic() + e.seconds
            except Exception as e:
                self.failed = True
                logger.warning("gen: live draft failed in chat {} ({}), sending the reply normally", self.chat_id, repr(e))

    async def close(self):
        """Call before sending the final reply: lets the request in flight
        finish (so no late draft shows up after the reply), but never waits long."""
        self.closed = True
        if self.task is None:
            return
        self.wake.set()
        try:
            await asyncio.wait_for(self.task, timeout=2)  # on timeout the task gets cancelled
        except Exception:
            pass


async def safe_log(level, title, description, debug=None):
    # a broken log channel should never stop the user getting their reply
    try:
        await getattr(dev, level)(MODULE, title, description, debug)
    except Exception:
        logger.opt(exception=True).warning("failed to send {} log", level)


async def _noop(text):
    pass


class Engine:
    """Downloads the model into data/models on first start, then runs it
    in-process. All the blocking torch stuff runs in worker threads."""

    def __init__(self, repo, data_folder):
        self.repo = repo
        self.dir = Path(data_folder) / "models" / repo.replace("/", "--")
        self.tokenizer = None
        self.model = None
        self.task = None
        self.lock = asyncio.Lock()  # one generation at a time, cpu only

    @property
    def ready(self):
        return self.model is not None

    @property
    def loading(self):
        return self.task is not None and not self.task.done()

    def start_loading(self):
        self.task = asyncio.create_task(self._load())

    async def _load(self):
        started = time.monotonic()
        try:
            if not all((self.dir / f).exists() for f in REQUIRED_FILES):
                await safe_log("info", "model_download", f"Downloading {self.repo} to {self.dir}")
                await asyncio.to_thread(self._download)
            await asyncio.to_thread(self._load_sync)
        except Exception as e:
            await safe_log("error", "model_failed", f"Could not load {self.repo}: {type(e).__name__}", repr(e))
            return
        await safe_log("info", "model_ready", f"{self.repo} ready in {time.monotonic() - started:.1f}s")

    def _download(self):
        from huggingface_hub import snapshot_download
        self.dir.mkdir(parents=True, exist_ok=True)
        snapshot_download(repo_id=self.repo, local_dir=self.dir, allow_patterns=DOWNLOAD_PATTERNS)

    def _load_sync(self):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        # in docker the cpu limit is lower than what torch sees on the host
        threads = os.getenv("MODEL_THREADS")
        if threads:
            torch.set_num_threads(int(threads))
        tokenizer = AutoTokenizer.from_pretrained(self.dir)
        model = AutoModelForCausalLM.from_pretrained(self.dir)
        model.eval()
        self.tokenizer, self.model = tokenizer, model

    def _generate_sync(self, prompt, streamer=None, cancel=None):
        import torch
        from transformers import StoppingCriteria, StoppingCriteriaList
        tok = self.tokenizer
        # keep the END of the prompt if it is too long, that's where "them:" is
        ids = tok(PROMPT_TEMPLATE.format(prompt=prompt))["input_ids"][-MAX_PROMPT_TOKENS:]
        input_ids = torch.tensor([ids])
        extra = {}
        if streamer is not None:
            extra["streamer"] = streamer
        if cancel is not None:
            class Cancelled(StoppingCriteria):
                # lets the async side stop generation early (stop string seen, too long)
                def __call__(self, input_ids, scores, **kwargs):
                    return torch.full((input_ids.shape[0],), cancel.is_set(),
                                      dtype=torch.bool, device=input_ids.device)
            extra["stopping_criteria"] = StoppingCriteriaList([Cancelled()])
        with torch.inference_mode():
            out = self.model.generate(
                input_ids=input_ids,
                attention_mask=torch.ones_like(input_ids),
                stop_strings=STOP,
                tokenizer=tok,
                pad_token_id=tok.eos_token_id,
                **extra,
                **GEN_KWARGS,
            )
        new = out[0][len(ids):]
        return cut_at_stop(tok.decode(new, skip_special_tokens=True)), len(new)

    async def generate(self, prompt):
        """Returns (text, token_count)."""
        async with self.lock:
            return await asyncio.to_thread(self._generate_sync, prompt)

    async def generate_stream(self, prompt, on_text):
        """Same as generate(), but calls `await on_text(text)` with the reply
        so far while it is being written. The text passed never contains a stop
        string, and streaming (and generation) stops as soon as one shows up.
        Returns (text, token_count)."""
        from transformers import AsyncTextIteratorStreamer
        async with self.lock:
            # has to be created inside the running loop
            streamer = AsyncTextIteratorStreamer(self.tokenizer, skip_prompt=True, skip_special_tokens=True)
            cancel = threading.Event()

            def run():
                try:
                    return self._generate_sync(prompt, streamer=streamer, cancel=cancel)
                except BaseException:
                    # the streamer only ends itself after a successful generate, don't leave the reader hanging
                    streamer.on_finalized_text("", stream_end=True)
                    raise

            task = asyncio.ensure_future(asyncio.to_thread(run))
            raw, shown = "", ""
            try:
                async for chunk in streamer:
                    raw += chunk
                    text, done = stream_view(raw)
                    if text and text != shown:
                        shown = text
                        try:
                            await on_text(text)
                        except Exception:
                            logger.opt(exception=True).warning("gen: on_text failed, not streaming anymore")
                            on_text = _noop
                    if done:
                        break
                cancel.set()  # no-op when it already finished on its own
                return await task
            finally:
                cancel.set()
                # don't release the lock while the thread is still on the model
                await asyncio.gather(task, return_exceptions=True)


async def register(bot, data):
    me = await bot.get_me()
    names = bot_usernames(me)
    if not names:
        logger.warning("gen: couldn't work out the bot username, /gen@name won't work")
    pattern = build_pattern(names)
    engine = Engine(data.get("model_repo") or DEFAULT_MODEL_REPO, data["data_folder"])
    engine.start_loading()  # downloads on first start, doesn't block startup

    # STREAM_DRAFTS=true: in private chats, show the reply as a live draft while
    # gpt2 is writing it (telegram only supports live drafts in private chats)
    stream_drafts = bool(data.get("stream_drafts"))
    # telegram's docs say live drafts only work in private chats. Groups get tried
    # anyway; the first time telegram refuses one, groups go back to the typing
    # indicator until the next restart.
    groups_ok = [True]

    async def generate_reply(event, prompt):
        """Returns (text, token_count)."""
        if stream_drafts and (event.is_private or groups_ok[0]):
            pusher = DraftPusher(bot, event.chat_id)
            try:
                if event.is_private:
                    # no typing action here, the draft is the "typing" indicator
                    return await engine.generate_stream(prompt, pusher.update)
                # in groups keep the typing indicator going, in case drafts get refused
                async with bot.action(event.chat_id, "typing"):
                    return await engine.generate_stream(prompt, pusher.update)
            finally:
                await pusher.close()
                if pusher.failed and not event.is_private and groups_ok[0]:
                    groups_ok[0] = False
                    await safe_log("warning", "drafts_groups", "telegram refused a live draft in a group, groups use the typing indicator from now on")
        async with bot.action(event.chat_id, "typing"):
            return await engine.generate(prompt)

    @bot.on(events.NewMessage(pattern=pattern, incoming=True))
    async def gen_handler(event):
        started = time.monotonic()
        cmd = event.pattern_match.group("cmd").lower()

        if not engine.ready:
            if not engine.loading:
                engine.start_loading()  # last attempt failed, try again
            await event.reply("still waking up, gimme a minute", parse_mode=None)
            return

        # 1. input from the command itself: /gen some text
        prompt = (event.pattern_match.group("args") or "").strip()
        source = "args"

        # 2. otherwise the message being replied to
        if not prompt and event.is_reply:
            replied = await event.get_reply_message()
            prompt = ((replied.raw_text if replied else "") or "").strip()
            source = "reply"

        # 3. otherwise a random starter
        if not prompt:
            starters = load_starters(data["config_folder"])
            if not starters:
                await safe_log("warning", "no_starters", "config/starters.txt is missing or empty, using fallback")
                starters = [FALLBACK_STARTER]
            prompt = random.choice(starters)
            source = "starter"

        # one line, not too long
        prompt = " ".join(prompt.split())[:MAX_INPUT_CHARS]

        try:
            reply, tokens = await generate_reply(event, prompt)
        except Exception as e:
            await event.reply("my brain fell out, try again later ig", parse_mode=None)
            dbg = await make_debug(data, event, prompt)
            await safe_log("error", "failed", f"Generation failed with {engine.repo}: {type(e).__name__}", repr(e) + (f" | {dbg}" if dbg else ""))
            return

        if not reply:
            await event.reply("...", parse_mode=None)
            await safe_log("warning", "empty", f"{engine.repo} returned nothing (input: {source})", await make_debug(data, event, prompt, reply))
            return

        # parse_mode=None: gpt2 loves random * and _ which would get eaten as markdown
        await event.reply(reply, parse_mode=None)

        elapsed = time.monotonic() - started
        debug = await make_debug(data, event, prompt, reply)  # dev mode only
        await safe_log("info", "generated", f"/{cmd} via {source}: {tokens} tokens in {elapsed:.1f}s ({engine.repo})", debug)

    # --- chatter: answer @mentions + randomly butt in -----------------------
    # needs privacy mode OFF in @BotFather (/setprivacy -> Disable) or telegram
    # only sends the bot commands, replies and mentions in groups, and the
    # random counter would barely move.
    rmin = max(1, int(os.getenv("RANDOM_MIN", RANDOM_MIN_DEFAULT)))
    rmax = max(rmin, int(os.getenv("RANDOM_MAX", RANDOM_MAX_DEFAULT)))
    mention_re = None
    alt = mention_group(names)
    if alt:
        mention_re = re.compile(rf"(?<!\w)@(?:{alt})(?!\w)", re.IGNORECASE)
    counters = {}  # chat_id -> [messages seen, threshold for the next random reply]

    async def chat_reply(event, prompt, source, quiet=True):
        # quiet: stay silent when it fails (random butt-ins), pms always get an answer
        started = time.monotonic()
        prompt = " ".join(prompt.split())[:MAX_INPUT_CHARS]
        if not prompt:
            return
        try:
            reply, tokens = await generate_reply(event, prompt)
        except Exception as e:
            if not quiet:
                await event.reply("my brain fell out, try again later ig", parse_mode=None)
            dbg = await make_debug(data, event, prompt)
            await safe_log("error", "failed", f"Generation failed with {engine.repo}: {type(e).__name__}", repr(e) + (f" | {dbg}" if dbg else ""))
            return
        if not reply:
            if not quiet:
                await event.reply("...", parse_mode=None)
            await safe_log("warning", "empty", f"{engine.repo} returned nothing (input: {source})", await make_debug(data, event, prompt, reply))
            return
        await event.reply(reply, parse_mode=None)
        debug = await make_debug(data, event, prompt, reply)  # dev mode only
        await safe_log("info", "generated", f"{source}: {tokens} tokens in {time.monotonic() - started:.1f}s ({engine.repo})", debug)

    @bot.on(events.NewMessage(incoming=True))
    async def chatter_handler(event):
        text = (event.raw_text or "").strip()
        # commands belong to their own handlers
        if not text or text.startswith("/"):
            return

        # 0. private chat: answer every message that isn't a command
        if event.is_private:
            if not engine.ready:
                if not engine.loading:
                    engine.start_loading()
                await event.reply("still waking up, gimme a minute", parse_mode=None)
                return
            await chat_reply(event, text, "pm", quiet=False)
            return

        # 1. mentioned by username -> always answer
        if mention_re and mention_re.search(text):
            if not engine.ready:
                if not engine.loading:
                    engine.start_loading()
                await event.reply("still waking up, gimme a minute", parse_mode=None)
                return
            prompt = mention_re.sub("", text).strip()
            if not prompt and event.is_reply:
                replied = await event.get_reply_message()
                prompt = ((replied.raw_text if replied else "") or "").strip()
            if not prompt:
                starters = load_starters(data["config_folder"]) or [FALLBACK_STARTER]
                prompt = random.choice(starters)
            await chat_reply(event, prompt, "mention")
            return

        # 2. a reply to one of the bot's own messages -> always answer
        if event.is_group and event.is_reply:
            replied = await event.get_reply_message()
            if replied and replied.sender_id == me.id:
                if not engine.ready:
                    if not engine.loading:
                        engine.start_loading()
                    await event.reply("still waking up, gimme a minute", parse_mode=None)
                    return
                await chat_reply(event, text, "reply")
                return

        # 3. random: every 50-200 messages in a group, use that message as input
        if not event.is_group:
            return
        state = counters.setdefault(event.chat_id, [0, random.randint(rmin, rmax)])
        state[0] += 1
        if state[0] < state[1]:
            return
        state[0], state[1] = 0, random.randint(rmin, rmax)
        # random replies are optional: skip if still loading or busy
        if not engine.ready or engine.lock.locked():
            return
        await chat_reply(event, text, "random")
