# MWI Shopping List and Crafting Helper — CN 兼容版

给 [Greasy Fork 原版脚本](https://greasyfork.org/en/scripts/569474) 打上「支持 `www.milkywayidlecn.com`」补丁后的副本。

## 安装

在 Tampermonkey 里新建脚本，或直接打开这个链接：

```
https://cdn.jsdelivr.net/gh/wwwe-stack/wewe@main/mwi-cn/MWI-Shopping-List-and-Crafting-Helper-CN.user.js
```

（备用地址：`https://raw.githubusercontent.com/wwwe-stack/wewe/main/mwi-cn/MWI-Shopping-List-and-Crafting-Helper-CN.user.js`）

装完后把原版（`MWI Shopping List and Crafting Helper`）停用或删掉，避免两个脚本同时在 .com 上跑。

## 自动更新

- 脚本的 `@updateURL` / `@downloadURL` 指向本仓库（jsDelivr CDN），Tampermonkey 照常自动更新。
- 版本号 = 上游版本 + `.1`（如 `2.10.1.1`），保证比上游高、能被 TM 判成新版本。
- 上游同步两条路（任一条生效即可）：
  1. **本机计划任务**（已配置）：Windows 任务计划 `MWI-CN sync`，每 6 小时跑
     `C:\Tools\mwi-cn\sync_local.py` → 经代理抓 Greasy Fork → 打补丁 → 有变化就推 GitHub 并 purge jsDelivr 缓存。日志 `C:\Tools\mwi-cn\sync.log`。
  2. **GitHub Actions**（可选）：把 `mwi-cn/github-workflow.yml` 放到
     `.github/workflows/mwi-cn-sync.yml` 即可云端每 6 小时同步。
     （当前 PAT 没有 Workflows 权限，推不了 workflow 文件，需要手动放。）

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
