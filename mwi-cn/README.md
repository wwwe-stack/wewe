# MWI Shopping List and Crafting Helper — CN 兼容版

给 [Greasy Fork 原版脚本](https://greasyfork.org/en/scripts/569474) 打上「支持 `www.milkywayidlecn.com`」补丁后的副本。

## 安装

点这个链接装进 Tampermonkey：

```
https://raw.githubusercontent.com/wwwe-stack/wewe/main/mwi-cn/MWI-Shopping-List-and-Crafting-Helper-CN.user.js
```

装完后把原版（`MWI Shopping List and Crafting Helper`）停用或删掉，避免两个脚本同时在 .com 上跑。

## 自动更新

- 本脚本 `@updateURL` 指向本仓库 raw 文件，Tampermonkey 会照常自动更新。
- GitHub Actions（`.github/workflows/mwi-cn-sync.yml`）每 6 小时从 Greasy Fork 拉一次原版，重新打补丁后提交；上游一更新，这边最多 6 小时内跟上。
- 版本号 = 上游版本 + `.1`（如 `2.10.1.1`），保证比上游高、能被 TM 判成新版本。

## 补丁内容（`patch_cn.py`）

| # | 原版 | 补丁后 |
|---|---|---|
| 1 | `@match` 只有 `.com` / `test.com` | 增加 `www.milkywayidlecn.com`、`milkywayidlecn.com` |
| 2 | `TRANSLATION_BUNDLE_URLS` 硬编码官方分块哈希 | 运行时按 `location.origin` + webpack chunk 表动态发现（chunk 10 = 中文词典，main = 英文） |
| 3 | `isGameSocket` 只认 `api.milkywayidle.com/ws` | 增加 `api.milkywayidlecn.com/ws` / `api-test.milkywayidlecn.com/ws` |
| 4 | `marketplace.json` 硬编码 `https://www.milkywayidle.com/...` | `location.origin + '/game_data/marketplace.json'` |
| 5 | 元数据 | 改名 `(CN)` / 换 namespace / 版本 `+ .1` / 更新地址指向本仓库 |

## 手动重跑

```bash
python mwi-cn/patch_cn.py - mwi-cn/MWI-Shopping-List-and-Crafting-Helper-CN.user.js
```
