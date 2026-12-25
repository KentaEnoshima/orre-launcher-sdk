# Orre Launcher SDK project guide

The [standalone SDK](https://github.com/chasem-dev/orre-launcher-sdk) provides the XD campaign recipe. Each project keeps a reviewed copy of the SDK. Use Bash from the project root.

| Command | Result |
| --- | --- |
| `./orre init ../my-quest` | Create a separate project in a new directory. |
| `./orre validate` | Check the manifest and required source files offline. |
| `./orre check` | Prepare the pinned engine, verify the export and run project checks. |
| `./orre build` | Run checks, generate assets, compile the engine and verify installed files. |
| `./orre play` | Verify the required inputs and outputs, then launch with a separate profile. |
| `./orre package` | Bundle committed source into `preview/<id>-<version>.tar.gz`. |

To inspect another project's manifest without running its scripts or reading its local settings, use `./orre validate ../my-quest` from a trusted SDK checkout. Validation cannot establish whether native code or scripts are safe.

## Build tools

The first check or build needs network access. The recipe downloads the [pinned dependencies](xd.sh) into `.deps/` and reuses them for later builds. Each project needs a separate dependency folder. Use `ORRE_DEPS` to move it.

### Ubuntu and Debian

```sh
sudo apt install build-essential cmake git python3-venv pkg-config libpng-dev libcairo2 \
    libsdl2-dev libegl-dev libgl-dev rsync
```

### macOS

Install the Xcode command line tools with `xcode-select --install`, then use Homebrew.

```sh
brew install cmake ninja llvm lld pkg-config libpng cairo python
```

### Windows

Use an [MSYS2](https://www.msys2.org/) MINGW64 shell. Run the following before cloning the SDK.

```sh
pacman -S --needed git make util-linux mingw-w64-x86_64-gcc mingw-w64-x86_64-cmake \
    mingw-w64-x86_64-ninja mingw-w64-x86_64-pkgconf mingw-w64-x86_64-SDL2 \
    mingw-w64-x86_64-libpng mingw-w64-x86_64-cairo mingw-w64-x86_64-python \
    mingw-w64-x86_64-python-pip mingw-w64-x86_64-python-numpy mingw-w64-x86_64-python-scipy \
    mingw-w64-x86_64-python-pillow mingw-w64-x86_64-python-cffi
```

Campaigns with custom tools may require additional dependencies. For example, Shadow Legacy uses Node.js for its asset generators.

## Manifest and inputs

In `orre.json`, set `sdkRelease` to the exact version in `src/orre-sdk/VERSION`. Use `sdkVersion` 1, `engine` of `xd` and `recipe` of `campaign`. Set a nonempty `name`, a lowercase hyphenated `id`, a `major.minor.patch` version and a `status` of `development`, `early-access` or `stable`.

Declare input keys in `inputs.check`, `inputs.build` and `inputs.play`. Build must include all images used for checks or play. Play requires XD and cannot require a cartridge. The SDK checks image headers before each phase.

| Key | Image | Default location | Override |
| --- | --- | --- | --- |
| `xd` | US Pokémon XD | `discs/GXXE01.iso` | `ORRE_XD` |
| `colosseum` | US Colosseum, revision 0 | `discs/GC6E01.iso` | `ORRE_COLOSSEUM` |
| `ultra` | Decrypted Ultra Sun or Ultra Moon | `discs/ultra.3ds` | `ORRE_ULTRA` |

Put machine-specific shell assignments in the ignored `local.env` file. Use absolute paths. The starter needs only XD. Set `ORRE_PROFILE` to override the default `~/.local/share/<id>-xd` directory.

## Customize a campaign

1. In `src/build.sh`, change the temporary engine export in `$work` before `orre_sources` records which files to compile. Keep the original campaign source and tools in `src/`.
2. Add logic tests before the check-only exit. Generate runtime assets under `$game` before `orre_compile` installs the executable.
3. List each required generated file in `outputs` relative to `preview/`, for example `art/town.bin`. The SDK checks for a nonempty file at each path. It checks the executable separately.
4. Add campaign-specific environment settings in `src/play.sh`. Test the build and launch with your own images.

## Package and update

Run `./orre package` from the root of a Git repository with the project source committed. The archive contains `src/`, `orre`, `orre.json` and standard launch scripts, Git settings, README and license files when present. Review all tracked files before sharing. Filename checks cannot detect every private or generated file.

To update the SDK, create a fresh starter from a reviewed release. Compare its `orre` and `src/orre-sdk/` with your copies and port relevant template changes into your build and play scripts. Update `sdkRelease` to match the new SDK. Keep your project ID, campaign version and campaign changes. Run validation, checks, build and play before committing the upgrade.

The MIT notice in the SDK directory covers the SDK and supplied starter code. Keep it with your project and license your original work separately.
