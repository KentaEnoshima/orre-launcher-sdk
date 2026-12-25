# Orre Launcher SDK

Build and package an XD campaign for [Orre Launcher](https://github.com/chasem-dev/orre-launcher). This repository includes the `orre` command, the XD build recipe and a working starter. You can create a project without downloading Shadow Legacy or installing the launcher.

## Create your first campaign

Start with Git, Bash and Python 3. Run these commands in a directory where you want both the SDK and your new project.

```sh
git clone --branch v1.0.0-beta.1 --depth 1 https://github.com/chasem-dev/orre-launcher-sdk.git
cd orre-launcher-sdk
./orre init ../my-quest
cd ../my-quest
./orre validate
```

Choose a new directory with a lowercase name, using hyphens between words. The directory name becomes the project ID. Your project gets its own SDK copy and can be built independently of the original clone.

### Build and play

Install the [platform tools](src/orre-sdk/README.md#build-tools) and supply your own US Pokémon XD disc image. Put it at `discs/GXXE01.iso` or set `ORRE_XD` to its absolute path.

```sh
./orre check
./orre build
./orre play
```

The first build downloads the pinned engine and tools. The starter runs the unmodified XD engine. Your compiled game lives under `preview/` and your save profile defaults to `~/.local/share/my-quest-xd`.

### Make it yours

| File | What to change |
| --- | --- |
| [orre.json](orre.json) | Set the display name, version, status, required images and generated files. Keep the ID stable across releases. |
| [src/build.sh](src/build.sh) | Apply your campaign changes to the temporary engine export, run your checks and generate assets. |
| [src/play.sh](src/play.sh) | Set runtime options before the executable starts. |
| [src/orre-sdk/](src/orre-sdk/) | Keep the SDK code together so you can review and update it separately. |

For a larger example, see the [Shadow Legacy campaign manifest](https://git.softwareauralabs.com/chase/shadow-legacy/-/blob/92ba3631aef8f383ba18323f53e8a49b7e00d436/orre.json). It uses both US GameCube discs for play and adds a 3DS image for the build.

### Share a build

Initialize Git in your new project. Review the files you intend to share, commit them and run `./orre package`. The result is a **source archive** in `preview/`. Players supply their own disc images and compile locally.

Packaging does not list a project in the launcher. Listings currently require a reviewed source revision and a launcher integration. Only run build and play commands from sources you trust. See the [project guide](src/orre-sdk/README.md) for the manifest, local settings and packaging rules.

## Versions

Pin a [release tag](https://github.com/chasem-dev/orre-launcher-sdk/releases) when starting a campaign. Each new project carries its SDK copy so an upstream release cannot silently change a player's build.

| Field in `orre.json` | Purpose |
| --- | --- |
| `sdkVersion` | Major compatibility level understood by the launcher. |
| `sdkRelease` | Exact SDK version bundled with the campaign, including the beta number. |
| `version` | Your campaign release, independent of the SDK. |

See the [changelog](CHANGELOG.md) and [release guide](docs/RELEASING.md) for the stable and beta process.

## Develop the SDK

`./orre --version` reports the SDK release. The `sdkVersion` field in a campaign manifest selects the supported manifest format. The campaign's own `version` names its source bundle.

Run the offline checks without game files.

```sh
./orre validate
python3 -B -m unittest discover -s src/orre-sdk/tests
```

## License

The SDK and starter code use the [MIT License](LICENSE). Generated projects keep the SDK notice in `src/orre-sdk/LICENSE`. You choose the license for your own campaign. External dependencies, games and game assets retain their own terms.
