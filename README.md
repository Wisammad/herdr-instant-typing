# herdr-instant-typing

Typing and deleting on a remote machine in [Herdr](https://herdr.dev) shows up instantly, like in [Mosh](https://mosh.org).

## Why

Herdr waits for the server to send back every letter before it draws it. On a server 290 ms away, every key takes about 300 ms. Mosh solves this, but Herdr's sidebar machines connect over SSH and cannot use it.

This patch draws the letter on your screen right away, then checks it against what the server sends. If the server disagrees, the server wins.

| Claude Code on a server ~290 ms away | Before | After |
|---|---|---|
| Typing a letter | ~300 ms | 0 to 2 ms |
| Backspace | ~290 ms | 0 to 1 ms |

Measured on one Mac and one server.

## Install

You need Herdr 0.9.5, Rust, Git and Python 3. Only the machine you type on needs it, not the servers.

```sh
git clone https://github.com/Wisammad/herdr-instant-typing
cd herdr-instant-typing
./install.sh
```

Then close the Herdr window (prefix, then `q`) and run `herdr` again. Your agents keep running. Your old Herdr is kept next to it as `herdr.original`.

It is on by default. To change it, in `~/.config/herdr/config.toml`:

```toml
[remote]
predictive_echo = "adaptive" # or "always" (default), "off"
```

## Good to know

- **Passwords:** with `always`, a password typed at a remote prompt can show on your screen for a moment. `adaptive` avoids that, but the first letters are slow.
- **Still slow:** Enter, edits in the middle of a line, and deleting a word that has punctuation in it.
- `herdr update` replaces this build. Run `./install.sh` again only if you are still on 0.9.5.
- Tested on an Apple silicon Mac with Claude Code. Linux and other agents are untested.

`stress.py` types like a person, typos and all, and reports every time text jumps backwards. How to run it is at the top of the file.

## Credit

Built on [Abhinav-ranish's predictive echo commit](https://github.com/Abhinav-ranish/herdr/commit/793969c88cdd7968ee4c746018195d21240c5514). Added here: an instant first letter, instant Backspace and word delete, and fixes for text that vanished and came back. Not affiliated with Herdr. Apache 2.0, like Herdr.
