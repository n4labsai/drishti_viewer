# macOS Finder integration

The native GUI host on macOS is `native/gui_macos.m` (AppKit, CoreGraphics, SF Mono / Menlo). Build the same Blood package on a Mac:

```sh
blood pkg fetch
blood build -o ./drishti
sh packaging/macos/build-app.sh
```

`build-app.sh` writes `Drishti.app` with `packaging/macos/Info.plist`, including `CFBundleDocumentTypes` for the formats Drishti already views. After copying `Drishti.app` to `/Applications`, Finder can offer **Open With Drishti**.

```sh
open -a "$PWD/Drishti.app" fixtures/sample.pdf
```

The CLI (`drishti FILE`) and terminal TUI (`drishti --interactive`) stay unchanged.
