# Build W2CtoMW β 0.1.0

## Hotfix 1 desktop-only rebuild

Use CPython 3.12 and PyInstaller 6.22.3 with pefile 2024.8.26. `tools/build_beta_hotfix.py` recompiles the modified `build_world` unit and desktop version string inside the verified beta executable while retaining other compressed Python units and bootstrap entries exactly. It checks that the original public source matches the frozen beta code and that the conversion-function ASTs are unchanged. It does not rebuild the native runtime or regenerate any assets.

Supply the original executable and its expected SHA from the β 0.1.0 Windows manifest, the original `public-converter/build_world.py` and `desktop.py` from the β 0.1.0 source ZIP, and an output executable path. See `python tools/build_beta_hotfix.py --help` for the required arguments. Update only the `build_world.py` and `desktop.py` hashes in the existing `_internal/compiler-identity.json` from the Hotfix source. Retain all other identity entries. Run `python tools/test_beta_hotfix_reference.py --stock "path/to/unmodified/MW"` for focused entry tests. The Windows patch includes only the rebuilt executable, updated identity and this Hotfix's guide; the matching full beta distribution is required.

## Complete beta build

The desktop converter uses CPython 3.12 x64 with Tk. The Win32 ASI and the geometry repacker are built with MSVC v143 and the Windows SDK. The ASI also uses the D3DX9 headers from Microsoft.DXSDK.D3DX and NFSPluginSDK at revision `d238bdffc648498840d17133edb256fa0310d355`. Place the SDK source under `third_party/NFSPluginSDK`. The source importer and vault helper use .NET. The importer uses the revisions in `tools/sourceworld.lock.json`, following the dependency layout in `compiler/source-world/SourceWorld.csproj`. The vault helper uses the local reference assemblies listed in `compiler/public-vault/PublicVault.csproj`.

Build the repacker with `msbuild compiler/native/Repack.vcxproj /p:Configuration=Release /p:Platform=x64`. For the ASI, prepare the generated headers and run `msbuild runtime/game-mw13/W2CMWv2.vcxproj /p:Configuration=Release /p:Platform=Win32 /p:W2CPublic=true` with `/p:D3DXInclude` set to the D3DX9 include directory.

The public source tree omits generated shaders, converted model and collision data, maps, world archives and packs. A complete binary rebuild needs the matching local generation inputs and generated headers for the native build, the geometry baker, the verified helper binaries and camera interpreter, and the world edit recipes. The matching binary release provides the runtime inputs under `_internal` and the two converted packs under `Resources`. Keep the generated files and original game/mod files outside public Git. The source checkout alone cannot produce the complete binary ZIP.

`tools/Build-PublicConverterDesktop.ps1` lists the Python versions and packaging input locations. Supply the local release profile named `rc7-current.json`, the verified standard and United runtime folders and the approved converter images through the local art folder. Use `-DistributionBuild` to omit the private profile from the binary package. Keep the Carbon and Undercover packs separate under `Resources`.

Verify the assembled ZIP with `tools/verify_public_converter_zip.py` and its release manifest. Run the frozen converter and test the generated worlds with and without World United in an isolated Most Wanted installation.
