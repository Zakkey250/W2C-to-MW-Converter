# W2CtoMW β 0.1.0 Hotfix 1

## English

This Hotfix changes the `L2RA.BUN` and `InGameA.bun` reference entry checks from whole-file SHA matching to native chunk-boundary and required-chunk checks. It also reports the affected file and failure. Automatically selected references prefer retained originals from an existing installation. `STREAML2RA.BUN` still requires the known unmodified identity because the existing conversion and installation depend on that layout; an unsupported stream is rejected with a specific explanation.

The world conversion steps, native runtime, Carbon/Undercover resources and supported-executable checks are unchanged. Later conversion and runtime compatibility checks still apply. Passing the entry check does not establish compatibility with every regional edition or modified world/attribute bank. This Hotfix does not add content or resume map development.

### Apply the Windows Hotfix

1. Keep the complete [β 0.1.0 Windows release](https://github.com/Zakkey250/W2C-to-MW-Converter/releases/tag/v0.1.0-beta). Extract it first if necessary. This Hotfix ZIP is an update, not a standalone converter.
2. Close the converter. Back up its `W2C-to-MW-Converter.exe` and `_internal/compiler-identity.json` together.
3. Extract `W2CtoMW-0.1.0-beta-hotfix.1-win-x64.zip` into that converter folder, replacing those two files. Keep `_internal`, `Resources` and all other original release files.
4. Start `W2C-to-MW-Converter.exe`. The title displays `β 0.1.0 Hotfix 1`. Retry the input check. A working installed game does not require reinstalling solely for this entry-check update.

To revert the converter update, restore both backed-up files together. Do not copy this Hotfix into the game folder. The source ZIP is for development and is not the Windows update.

### Installation troubleshooting — delegating to Codex

Codex with local file access can inspect an installation failure and install or reinstall the mod. Provide the release location, original W2C files, optional World United originals, target game, unmodified MW reference, quality and Atmosphere choice.

Possible causes to distinguish include:

- The MW reference points to a previously converted game or an asset folder modified by another mod.
- The reference uses a different edition/layout; this entry check can pass while a later conversion dependency remains unsupported.
- Required files are missing, truncated, corrupt or mixed between releases. A ZIP or its source directory was selected instead of the required game folder.
- The target executable, ASI loader or another required dependency is unsupported. These checks are separate from the MW asset-reference check.
- An audio or other attribute mod changed `GLOBAL/attributes.bin`. This can cause pursuit compatibility rejection later; this Hotfix does not remove that check.
- Reinstallation is using incompatible retained originals, an incomplete prior installation or a mismatched output package.

Example request:

> Use W2CtoMW β 0.1.0 with Hotfix 1 to install or reinstall into [target game folder]. The converter is at [path], W2C originals at [path], World United originals at [path / disabled], and the unmodified MW reference at [path]. Use [NORMAL / WORLD / X360] quality and Atmosphere [ON / OFF]. Identify which check failed and inspect the actual files and logs. Preserve my saves, Save Virtualizer state, settings, language resources and unrelated mods; back up files before changes. Convert into a separate output folder, install the result, check that the world loads twice, close the game and helpers you started, and report any remaining issue. Do not bypass unrelated compatibility checks just to make the installation proceed.

A previous X360/World United installation was checked through two world loads. Its audio-modified attribute bank needed a separate compatibility investigation: all 274 relevant pursuit collections were checked before adjusting compatibility information. That result does not establish compatibility for another installation. The source CLI requires matching tools, resources and dependencies from the binary release.

### Verification scope

Focused entry tests cover the stock reference, valid unknown non-stream hashes, rejection of an unsupported stream, missing required chunks, empty required chunks, truncated headers, out-of-range sizes and retained-original selection. Only the `build_world` frozen Python module and the desktop version string are rebuilt; the other 1,283 PYZ modules and other bootstrap scripts are retained exactly. Conversion-function ASTs outside the entry functions are unchanged. No full world reconversion or gameplay test was performed for this Hotfix, as requested.

## 日本語

`L2RA.BUN` と `InGameA.bun` の参考元の入口検査を、ファイル全体のSHA一致から、ネイティブチャンクの境界と必要チャンクの検査へ変更しました。失敗したファイルと理由を表示します。参考元の自動選択では、既存導入の保存済み原本を優先します。`STREAML2RA.BUN` は既存の変換・導入処理が特定のレイアウトを前提とするため、既知の無改造ハッシュ条件を維持し、不一致の理由を明示します。

ワールド変換工程、ネイティブランタイム、Carbon/Undercover資源、対象EXEの検査は従来どおりです。後段の変換・実行時の互換性検査も適用されます。入口の合格だけで、すべての地域版や変更済みワールド・属性bankに対応したとは判断できません。追加コンテンツやマップ開発の再開を含む更新ではありません。

### 適用方法

1. [β 0.1.0のWindows完全版](https://github.com/Zakkey250/W2C-to-MW-Converter/releases/tag/v0.1.0-beta)を用意します。Hotfix単体では起動できません。
2. コンバーターを終了し、`W2C-to-MW-Converter.exe` と `_internal/compiler-identity.json` をセットでバックアップします。
3. `W2CtoMW-0.1.0-beta-hotfix.1-win-x64.zip` をコンバーターのフォルダーへ展開し、この2ファイルを上書きします。既存の `_internal`、`Resources` などは残します。
4. 起動後、タイトルの `β 0.1.0 Hotfix 1` を確認し、入力検査をやり直します。この入口検査の更新だけを理由に、正常に遊べるゲームを再インストールする必要はありません。

戻す場合はバックアップした2ファイルをセットで復元してください。ゲームフォルダーへの配置は不要です。source ZIPは開発用で、Windows更新用ではありません。

### インストールで困った場合 — Codexへの委託

ローカルファイルを扱えるCodexに、失敗原因の調査とインストール・再インストールを委託できます。リリースの場所、W2C原本、必要ならWorld United原本、導入先、無改造MWの参考元、画質とAtmosphere設定を伝えてください。

原因候補には、次の違いがあります。

- 参考元として、変換済みゲームや別MODで資源が変更されたフォルダーを指定している。
- 参考元の版・レイアウトが異なり、入口は通っても後段で使う資源に未対応部分がある。
- 必要ファイルの不足・破損・異なるリリースの混在、指定するフォルダーの取り違えがある。
- 対象EXE、ASI loader、必須依存物が未対応。MW参考資源の入口検査とは別の条件で止まっている。
- 音声MODなどが `GLOBAL/attributes.bin` を変更し、後段の追跡データ互換性検査で止まっている。このHotfixでは同検査を解除していない。
- 再インストール時の保存済み原本、途中で止まった導入状態、導入する変換済みパッケージの組み合わせが合っていない。

依頼文の例:

> W2CtoMW β 0.1.0＋Hotfix 1で、[ゲームの導入先]へインストール／再インストールしてください。コンバーターは[場所]、W2C原本は[場所]、World United原本は[場所／無効]、無改造MWの参考元は[場所]です。画質は[NORMAL／WORLD／X360]、Atmosphereは[ON／OFF]にしてください。どの検査で止まったかを実ファイルとログから調べ、セーブ・Save Virtualizer・設定・言語資源・既存MODを保持し、変更前にバックアップしてください。別の出力フォルダーへ変換してから導入し、ワールドが2回読み込めるか確認し、起動したゲームと補助プロセスを終了して結果を報告してください。別の互換性検査を根拠なく解除して進めないでください。

以前のX360＋World United環境では2回のワールド読み込みを確認しています。その環境では音声変更後の属性bankが問題となり、追跡用274件を照合してから互換性情報を調整しました。別環境の成功を保証する記録ではありません。公開ソースのCLIを利用する場合は、同じ配布版のツール・資源・依存パッケージが必要です。

### 今回の確認範囲

入口について、無改造参考元、STREAM以外の構造が正常な未知SHA、未対応STREAMの拒否、必要チャンク不足・空チャンク・ヘッダー欠け・範囲外サイズ、保存済み原本の選択を確認しました。凍結Pythonコードは `build_world` と画面の版表記を再構築し、他の1,283 PYZモジュールと他の起動スクリプトを完全一致で保持しています。入口以外の変換関数のASTも一致しています。指示に従い、ワールド全変換・走行の再試験は省略しました。
