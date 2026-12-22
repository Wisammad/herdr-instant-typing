#!/usr/bin/env -S uv run --script
# /// script
# dependencies = ["pyte"]
# ///
"""Types like a person into Claude Code on a server, through a Herdr sidebar machine, and reports
every time the text on screen jumps backwards. It never sends a message.

    ./stress.py you@server /folder/on/the/server [path/to/herdr] [--stalls]

--stalls also freezes the connection for up to 2.5 s now and then, like bad Wi-Fi.

The server needs Herdr at ~/.local/bin/herdr and a signed-in `claude` that trusts the
folder. It uses its own Herdr session there ("typing-test-...") and deletes it at the end.
"""
import fcntl, json, os, pty, random, re, select, shutil, signal, struct, subprocess, sys, tempfile, termios, threading, time

import pyte

STALLS = "--stalls" in sys.argv
if STALLS:
    sys.argv.remove("--stalls")
if len(sys.argv) < 3:
    sys.exit(__doc__)
server, folder = sys.argv[1:3]
binary = sys.argv[3] if len(sys.argv) > 3 else shutil.which("herdr")
SESSION = f"typing-test-{os.getpid()}"
REMOTE = f"~/.local/bin/herdr --session {SESSION}"
BACKSPACE, WORD_DELETE, LINE_DELETE = b"\x7f", b"\x1b\x7f", b"\x15"
WORDS = "the ride home was fine but maria más tarde wants another car near school when rain comes".split()


def ssh(command):
    return subprocess.run(["ssh", server, command], check=True, capture_output=True, text=True).stdout


def start_claude():
    ssh(f"nohup setsid {REMOTE} server >/dev/null 2>&1 </dev/null & sleep 3")
    made = json.loads(ssh(f"{REMOTE} workspace create --cwd '{folder}' --label typing-test"))
    ssh(f"{REMOTE} agent start typist --kind claude --pane {made['result']['root_pane']['pane_id']}")
    ssh(f"{REMOTE} agent focus typist")


class Screen(pyte.Screen):
    def report_device_status(self, *args, **kwargs): pass
    def report_device_attributes(self, *args, **kwargs): pass


class Window:
    """A real Herdr window with its own settings, already on the server's test session."""

    def __init__(self, home):
        machine = "0" * 32
        state = os.path.join(home, "s/herdr/client")
        os.makedirs(state)
        os.makedirs(os.path.join(home, "c/herdr"))
        with open(os.path.join(home, "c/herdr/config.toml"), "w") as f:
            f.write("onboarding = false\n")
        with open(os.path.join(state, "endpoints.json"), "w") as f:
            json.dump({"version": 1, "ssh": [{"id": machine, "label": "server", "target": server,
                                              "session": SESSION, "enabled": True}]}, f)
        with open(os.path.join(state, "endpoint-selection.json"), "w") as f:
            json.dump({"version": 1, "selected_profile": machine}, f)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("HERDR")}
        self.env.update(TERM="xterm-256color", XDG_CONFIG_HOME=os.path.join(home, "c"),
                        XDG_STATE_HOME=os.path.join(home, "s"))
        self.screen = Screen(140, 40)
        self.stream = pyte.ByteStream(self.screen)
        self.pid, self.fd = pty.fork()
        if self.pid == 0:
            os.execve(binary, [binary, "--session", "t"], self.env)
        fcntl.ioctl(self.fd, termios.TIOCSWINSZ, struct.pack("HHHH", 40, 140, 0, 0))
        os.kill(self.pid, signal.SIGWINCH)

    def send(self, keys):
        os.write(self.fd, keys)

    def pump(self, seconds):
        end = time.time() + seconds
        while (left := end - time.time()) > 0:
            if select.select([self.fd], [], [], left)[0]:
                data = os.read(self.fd, 65536)
                self.stream.feed(re.sub(rb"\x1b\[[<>=?][0-9;:]*[a-gi-km-z]", b"", data))

    def typed(self):
        """The text in Claude's input box, wrapped lines joined."""
        rows = [row.split("│", 1)[-1] for row in self.screen.display]
        top = next((i for i in reversed(range(len(rows))) if "❯" in rows[i]), None)
        if top is None:
            return None
        text = [rows[top].split("❯", 1)[1]]
        for row in rows[top + 1:]:
            if "───" in row:
                break
            text.append(row)
        text = " ".join(" ".join(text).replace("\xa0", " ").split())
        return "" if text.startswith('Try "') else text  # Claude's hint in an empty box

    def connection(self):
        """The ssh process that carries this window's traffic."""
        rows = [row.split(None, 2) for row in subprocess.run(
            ["ps", "-axo", "pid,ppid,command"], capture_output=True, text=True, check=True).stdout.splitlines()]
        socket = next(re.search(r"-S (\S+)-%C", row[2]) for row in rows if row[1] == str(self.pid) and " -S " in row[2])
        return next(int(row[0]) for row in rows if row[2].startswith(f"ssh: {socket[1]}-"))

    def close(self):
        os.kill(self.pid, signal.SIGTERM)
        os.close(self.fd)  # it cannot exit while its last output is unread
        os.waitpid(self.pid, 0)
        subprocess.run([binary, "--session", "t", "server", "stop"], env=self.env, capture_output=True)


def script(seed, length):
    """[(key, pause)] and the text after each key."""
    rng, keys, text, states = random.Random(seed), [], "", [""]

    def add(key, new_text, pause):
        nonlocal text
        text = new_text
        keys.append((key, pause))
        states.append(" ".join(text.split()))

    while len(keys) < length:
        for char in rng.choice(WORDS) + " ":
            add(char.encode(), text + char, rng.choice([.02, .04, .06, .09, .14]))
        what = rng.random()
        if what < .25:
            for _ in range(rng.randint(1, 7)):
                add(BACKSPACE, text[:-1], .035)
        elif what < .45:
            words = text.split()[:-1]
            add(WORD_DELETE, " ".join(words) + " " if words else "", .1)
        elif what < .55:
            keys[-1] = (keys[-1][0], .9)
    return keys, states


def stress(window, seed):
    keys, states = script(seed, 140)
    shown = sent = instant = 0
    backwards, unexpected, previous = [], [], None

    def look():
        nonlocal shown, previous
        now = window.typed()
        if now == previous:
            return
        previous = now
        ahead = next((n for n in range(shown, sent + 1) if states[n] == now), None)
        if ahead is not None:
            shown = ahead
        elif now in states[:shown]:
            backwards.append((states[shown][-30:], now[-30:]))
            shown = max(n for n in range(shown) if states[n] == now)
        else:
            unexpected.append((states[shown][-30:], str(now)[-30:]))

    rng, connection = random.Random(seed), window.connection() if STALLS else 0
    for number, (key, pause) in enumerate(keys):
        if STALLS and number % 35 == 20:
            os.kill(connection, signal.SIGSTOP)
            threading.Timer(rng.uniform(.8, 2.5), os.kill, (connection, signal.SIGCONT)).start()
        window.send(key)
        sent += 1
        end = time.time() + pause
        while time.time() < end:
            window.pump(.008)
            look()
        instant += previous == states[sent]
    end = time.time() + (4 if STALLS else 2)
    while time.time() < end:
        window.pump(.01)
        look()
    right = window.typed() == states[-1]
    print(f"seed {seed}: {len(keys)} keys, {100 * instant // len(keys)}% shown before the next key, "
          f"jumped backwards {len(backwards)}, unexpected {len(unexpected)}, final text right: {right}", flush=True)
    for before, after in backwards + unexpected:
        print(f"    {before!r} -> {after!r}")
    return right and not backwards and not unexpected


start_claude()
with tempfile.TemporaryDirectory(prefix="h", dir="/tmp") as home:
    window = Window(home)
    try:
        window.pump(16)
        if window.typed() is None:
            sys.exit("Claude's input box did not appear:\n" + "\n".join(window.screen.display))
        good = True
        for seed in (1, 2):
            good &= stress(window, seed)
            for _ in range(4):
                window.send(LINE_DELETE)
                window.pump(.5)
    finally:
        window.close()
        ssh(f"{REMOTE} server stop; sleep 2; {REMOTE} session delete {SESSION}")
sys.exit(0 if good else 1)
