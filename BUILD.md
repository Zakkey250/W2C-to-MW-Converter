# Build W2CtoMW β 0.1.0

## Converter Beta 0.1.1 Windows update

Use the verified Hotfix 2 executable and source tag as the input to `tools/build_beta_hotfix.py`. Recompile `build_world.py`, `convert.py`, `install.py` and `rc7_carbon_pack.py` with `--module` and `desktop.py` with `--script`. Refresh the corresponding compiler identity entries.

To update the Carbon resource pack, use `publish_component` with the verified Carbon conversion work folder containing the merged attribute results and complete ModScript. For an existing matching Carbon pack, unpack it, call `write_vault_script` with the verified pursuit work folder, add the script and audit rows to its component manifest, and rebuild with `rc7_resource_pack.write_pack`. Include the updated Carbon pack, executable, compiler identity and `CHANGELOG-0.1.1.md` in the Windows update ZIP for Hotfix 2.

## Hotfix 2 Windows patch

Use CPython 3.12, PyInstaller 6.22.3 and pefile 2024.8.26. Verify the official β 0.1.0 and Hotfix 1 ZIPs using their published checksums. `tools/build_beta_hotfix.py` checks that the selected frozen modules match the public source at `v0.1.0-beta-hotfix.1` before replacing them. It verifies all other Python modules and bootstrap entries byte for byte.

Use the Hotfix 1 desktop executable as the base for the desktop rebuild. Pass `desktop.py` with `--script` and pass `build_world.py`, `install.py`, `pursuit.py`, `native_sky.py`, `native_utilities.py`, `toll_compile.py` and `rc7_layout.py` with `--module`. Each argument takes the file's repo-relative path. Rebuild the standalone rollback executable from the original β 0.1.0 ZIP with `install.py` as its only changed module. Use `--base-ref v0.1.0-beta-hotfix.1` for both builds. In the Hotfix 1 `_internal/compiler-identity.json`, refresh the entries whose sources changed and retain the other values.

Run `python tools/test_beta_hotfix_reference.py --stock "path/to/unmodified/MW"`. Package the two executables, the compiler identity and `HOTFIX-2.md` using the same relative paths as the full beta distribution.

## Complete beta build

The desktop converter uses CPython 3.12 x64 with Tk. The Win32 ASI and the geometry repacker are built with MSVC v143 and the Windows SDK. The ASI also uses the D3DX9 headers from Microsoft.DXSDK.D3DX and NFSPluginSDK at revision `d238bdffc648498840d17133edb256fa0310d355`. Place the SDK source under `third_party/NFSPluginSDK`. The source importer and vault helper use .NET. The importer uses the revisions in `tools/sourceworld.lock.json`, following the dependency layout in `compiler/source-world/SourceWorld.csproj`. The vault helper uses the local reference assemblies listed in `compiler/public-vault/PublicVault.csproj`.

Build the repacker with `msbuild compiler/native/Repack.vcxproj /p:Configuration=Release /p:Platform=x64`. For the ASI, prepare the generated headers and run `msbuild runtime/game-mw13/W2CMWv2.vcxproj /p:Configuration=Release /p:Platform=Win32 /p:W2CPublic=true` with `/p:D3DXInclude` set to the D3DX9 include directory.

The public source tree omits generated shaders, converted model and collision data, maps, world archives and packs. A complete binary rebuild needs the matching local generation inputs and generated headers for the native build, the geometry baker, the verified helper binaries and camera interpreter, and the world edit recipes. The matching binary release provides the runtime inputs under `_internal` and the two converted packs under `Resources`. Keep the generated files and original game/mod files outside public Git. The source checkout alone cannot produce the complete binary ZIP.

`tools/Build-PublicConverterDesktop.ps1` lists the Python versions and packaging input locations. Supply the local release profile named `rc7-current.json`, the verified standard and United runtime folders and the approved converter images through the local art folder. Use `-DistributionBuild` to omit the private profile from the binary package. Keep the Carbon and Undercover packs separate under `Resources`.

Verify the assembled ZIP with `tools/verify_public_converter_zip.py` and its release manifest. Run the frozen converter and test the generated worlds with and without World United in an isolated Most Wanted installation.
