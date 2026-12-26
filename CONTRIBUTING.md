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

## Platform checks

* `sh tools/check-portable.sh` on Linux builds a native library and both WebAssembly
  variants. Install LLVM with WebAssembly, LLD and Node.js 22. See the
  [checkpoint exchange](docs/checkpoints.md#exchange-a-live-scene-between-hosts).
* `sh tools/check-android.sh` on Linux x86-64 uses the Android NDK under
  `ANDROID_NDK_HOME` to link an ARM64 shared library and check its exported symbol.
* `sh tools/check-ios.sh` on Apple Silicon uses Xcode to link device and simulator
  static libraries and C clients. It creates a temporary iPhone simulator from an
  installed runtime, runs the checks and removes that simulator on exit.

Use the [Blood 0.0.23 target matrix](https://github.com/anomalyco/blood/blob/v0.0.23/docs/targets.md)
when choosing an output format. Physical-device testing is a separate step.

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
