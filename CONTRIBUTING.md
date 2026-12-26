# Contributing to becs

For a large change, please open an issue first. Describe the behavior you need, the proposed API
and how to test it. See the [roadmap](README.md#status).

## Build and test

You need [Blood 0.0.23](https://github.com/anomalyco/blood#get-started) or later.

```sh
blood test --release      # while you work
blood check && blood lint # before you commit
```

On Linux, Blood links with Clang 16 or later: `sudo apt install clang lld` on Debian and Ubuntu. On Windows it needs
Clang and the Visual Studio Build Tools, as [its guide](https://github.com/anomalyco/blood/blob/HEAD/docs/windows-bootstrap.md#install-it) says.

Run `python tools/check_api.py` with Blood 0.0.23 to test the public package
boundary. It runs the README example, compiles a valid consumer and checks the diagnostics for private
identity fields, invalidated records, conflicting edits and escaping batch views.
The [comparison instructions](benchmarks/reference/README.md) cover the scalar
models and optional external clients.

## Follow Flecs

[Flecs](https://github.com/SanderMertens/flecs) is the reference for what an operation does. When becs does something
in another way, as with the schedule of Bevy or the sparse sets of EnTT, say so in the code and say why.

## The pictures

What is in `assets/` is drawn by one command. It needs Python 3, and Chrome for the PNG image:

```sh
python tools/cards.py
```

Do not edit what it makes: `tools/art.py` has the mark and the picture of becs. `tools/ink.py`, `tools/solid.py` and
`tools/cards.py` are the same in all the [family](README.md#the-family).

## Guidelines

- Write code, comments, commits and documentation in English.
- Follow the [Blood style guide](https://github.com/anomalyco/blood/blob/HEAD/docs/blood-style.md).
- Add a test for each behavior you add or fix.
- When you port code or tests, say where they come from, and add their license to `THIRD-PARTY-NOTICES.md`.
- Publish only times that were measured, with how to repeat them.

By contributing, you agree to license your work under the [MIT License](LICENSE).
