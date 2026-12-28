#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把官方 MWI Shopping List and Crafting Helper 油猴脚本打上「CN 站兼容」补丁。

上游：https://update.greasyfork.org/scripts/569474/MWI%20Shopping%20List%20and%20Crafting%20Helper.user.js
用法：python patch_cn.py [上游文件 | URL] [输出文件]
每次上游发新版重新跑一次即可（GitHub Actions 里定时跑）。

补丁点（4 处 + 元数据）：
  1. @match 增加 www.milkywayidlecn.com / milkywayidlecn.com
  2. TRANSLATION_BUNDLE_URLS 硬编码 .com 分块哈希 → 运行时按当前 origin + webpack chunk 表动态发现
  3. isGameSocket 只认 api.milkywayidle.com/ws → 增加 api(-test).milkywayidlecn.com/ws
  4. marketplace.json 硬编码 www.milkywayidle.com → location.origin
  5. 元数据：改名(CN)/换 namespace/版本号追加 .1/@updateURL 指向本仓库
"""
import os
import re
import sys
import urllib.request

UPSTREAM = ('https://update.greasyfork.org/scripts/569474/'
            'MWI%20Shopping%20List%20and%20Crafting%20Helper.user.js')
REPO_RAW = ('https://raw.githubusercontent.com/wwwe-stack/wewe/'
            'main/mwi-cn/MWI-Shopping-List-and-Crafting-Helper-CN.user.js')

DYNAMIC_URLS_FN = r'''  // [CN patch] Translation bundle URLs are discovered at runtime from the
  // current origin (milkywayidle.com / milkywayidlecn.com) so bundle hash
  // changes never need a manual edit.
  function _cnFindTranslationBundleUrls() {
    const origin = location.origin;
    const out = [];
    const seen = new Set();
    const push = u => { if (u && !seen.has(u)) { seen.add(u); out.push(u); } };

    // 1) chunks already referenced by the document (main + vendor)
    for (const s of document.querySelectorAll('script[src]')) {
      const u = s.src || '';
      if (/\/static\/js\/(main|\d+)\.[0-9a-f]+(\.chunk)?\.js/.test(u)) push(u);
    }

    // 2) lazy chunks: read the webpack runtime chunk map, e.g.
    //    {3:"2de4ed23",4:"d4bf5f1c",...,10:"b39414a8"}
    const map = {};
    for (const sc of document.querySelectorAll('script:not([src])')) {
      const t = sc.textContent || '';
      const re = /\{(?:\d+\s*:\s*"[0-9a-f]{8}"\s*,?\s*)+\}/g;
      let m;
      while ((m = re.exec(t))) {
        const inner = m[0].matchAll(/(\d+)\s*:\s*"([0-9a-f]{8})"/g);
        for (const mm of inner) map[mm[1]] = mm[2];
      }
    }
    // Chunk 10 is the locale bundle (holds the zh dictionaries). Prefer it so
    // we do not download every lazy chunk; fall back to all if it is absent.
    const ids = Object.keys(map);
    const pick = ids.indexOf('10') >= 0 ? ['10'] : ids;
    for (const k of pick) push(origin + '/static/js/' + k + '.' + map[k] + '.chunk.js');
    return out;
  }
'''

TRANSLATION_URLS_RE = re.compile(
    r"  const TRANSLATION_BUNDLE_URLS = \[\n(?:.*\n)*?  \];\n")
ATTEMPT_URLS_RE = re.compile(r"      const urls = TRANSLATION_BUNDLE_URLS;\n")

IS_SOCKET_RE = re.compile(
    r"    return url\.includes\('api\.milkywayidle\.com/ws'\) \|\| "
    r"url\.includes\('api-test\.milkywayidle\.com/ws'\);\n")

MARKET_URL_RE = re.compile(
    r"    const URL = 'https://www\.milkywayidle\.com/game_data/marketplace\.json';\n")


def sub1(src, pattern, repl, what):
    if isinstance(pattern, re.Pattern):
        new, n = pattern.subn(lambda m: repl, src, count=1)
    else:
        new, n = re.subn(pattern, lambda m: repl, src, count=1, flags=re.M)
    if n != 1:
        raise SystemExit('[patch] anchor not found: ' + what)
    return new


def patch(src: str) -> str:
    # 1. @match —— 加上 CN 域名
    src = sub1(
        src,
        r"// @match        https://test\.milkywayidle\.com/\*\n",
        "// @match        https://test.milkywayidle.com/*\n"
        "// @match        https://www.milkywayidlecn.com/*\n"
        "// @match        https://milkywayidlecn.com/*\n",
        '@match')

    # 2. 元数据：名字 / namespace / 版本号 / 更新地址
    src = sub1(
        src,
        r"^// @name         MWI Shopping List and Crafting Helper\n",
        "// @name         MWI Shopping List and Crafting Helper (CN)\n",
        '@name')
    src = sub1(
        src,
        r"^// @name:zh-CN   .*\n",
        "// @name:zh-CN   MWI 制作购物助手（CN 兼容版）\n",
        '@name:zh-CN')
    src = sub1(
        src,
        r"^// @namespace    .*\n",
        "// @namespace    mwi-helper-cn-patch\n",
        '@namespace')

    m = re.search(r"^// @version      (\S+)\s*$", src, flags=re.M)
    if not m:
        raise SystemExit('[patch] anchor not found: @version')
    ver = m.group(1)
    if not re.fullmatch(r"\d+(\.\d+)*", ver):
        ver = re.match(r"\d+(\.\d+)*", ver).group(0)
    src = src[:m.start()] + "// @version      %s.1" % ver + src[m.end():]

    src = sub1(
        src,
        r"^// @downloadURL .*\n",
        "// @downloadURL %s\n" % REPO_RAW,
        '@downloadURL')
    src = sub1(
        src,
        r"^// @updateURL .*\n",
        "// @updateURL %s\n" % REPO_RAW,
        '@updateURL')

    # 3. 翻译分块地址：硬编码 → 运行时发现
    src = sub1(src, TRANSLATION_URLS_RE, DYNAMIC_URLS_FN, 'TRANSLATION_BUNDLE_URLS')
    src = sub1(
        src, ATTEMPT_URLS_RE,
        "      const urls = _cnFindTranslationBundleUrls();\n",
        'attempt() urls')

    # 4. socket 识别：加上 CN 的 api 域名
    src = sub1(
        src, IS_SOCKET_RE,
        "    return url.includes('api.milkywayidle.com/ws') || "
        "url.includes('api-test.milkywayidle.com/ws') || "
        "url.includes('api.milkywayidlecn.com/ws') || "
        "url.includes('api-test.milkywayidlecn.com/ws');\n",
        'isGameSocket')

    # 5. marketplace.json 用当前站点
    src = sub1(
        src, MARKET_URL_RE,
        "    const URL = location.origin + '/game_data/marketplace.json';\n",
        'marketplace URL')

    return src


def _fetch(url):
    """GET url; try direct first, then local proxy (greasyfork is blocked on CN ISPs)."""
    req = urllib.request.Request(url, headers={'User-Agent': 'pi-patch'})
    proxy = os.environ.get('MWI_PROXY', 'http://127.0.0.1:10808')
    openers = [urllib.request.build_opener()]
    if proxy:
        openers.append(urllib.request.build_opener(
            urllib.request.ProxyHandler({'http': proxy, 'https': proxy})))
    last = None
    for op in openers:
        try:
            return op.open(req, timeout=45).read().decode('utf-8')
        except Exception as e:  # noqa: BLE001
            last = e
    raise last


def load(src_arg):
    if src_arg and (src_arg.startswith('http://') or src_arg.startswith('https://')):
        return _fetch(src_arg)
    if src_arg:
        with open(src_arg, encoding='utf-8') as f:
            return f.read()
    return _fetch(UPSTREAM)


def main():
    src_arg = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] != '-' else None
    out_arg = sys.argv[2] if len(sys.argv) > 2 else \
        'MWI-Shopping-List-and-Crafting-Helper-CN.user.js'
    src = load(src_arg)
    patched = patch(src)
    with open(out_arg, 'w', encoding='utf-8', newline='\n') as f:
        f.write(patched)
    print('patched -> %s (%d bytes, upstream %d bytes)' %
          (out_arg, len(patched), len(src)))


if __name__ == '__main__':
    main()
