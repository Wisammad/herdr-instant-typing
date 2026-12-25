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

You need Herdr 0.9.5 on a Mac or Linux. Only the machine you type on needs it, not the servers.

```sh
herdr plugin install Wisammad/herdr-instant-typing
```

Then close the Herdr window (prefix, then `q`) and run `herdr` again. Your agents keep running.

**This replaces your `herdr` program.** Herdr plugins cannot change how typing is drawn, so the plugin downloads a patched Herdr 0.9.5, checks it, and keeps yours next to it. To go back:

```sh
mv "$(command -v herdr).original" "$(command -v herdr)"
herdr plugin uninstall wisammad.instant-typing
```

The downloads are built [on GitHub](.github/workflows/release.yml) from Herdr's own source plus [the patch](instant-typing.patch). To build it yourself, clone this repo and run `./build.sh` (needs Rust, Git and Python 3).

It is on by default. To change it, in `~/.config/herdr/config.toml`:

```toml
[remote]
predictive_echo = "adaptive" # or "always" (default), "off"
```

## Good to know

- **Passwords:** with `always`, a password typed at a remote prompt can show on your screen for up to 5 seconds. `adaptive` avoids that, but the first letters are slow.
- **Still slow:** Enter, edits in the middle of a line, and deleting a word that has punctuation in it.
- `herdr update` replaces this build, and a newer Herdr needs a newer version of this plugin. After an update, delete `herdr.original` instead of going back to it.
- Typing was tested on an Apple silicon Mac with Claude Code. On Linux only installing and undoing were tested. Other agents and typing on Intel Macs are untested.

`stress.py` types like a person, typos and all, and reports every time text jumps backwards. `--stalls` also freezes the connection now and then. How to run it is at the top of the file.

## Credit

Built on [Abhinav-ranish's predictive echo commit](https://github.com/Abhinav-ranish/herdr/commit/793969c88cdd7968ee4c746018195d21240c5514). Added here: an instant first letter, instant Backspace and word delete, and fixes for text that vanished and came back. Not affiliated with Herdr. Apache 2.0, like Herdr.
