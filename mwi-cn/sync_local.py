#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
本地同步：Greasy Fork 上游 -> patch_cn 打补丁 -> 有变化就推 GitHub。

计划任务每 6 小时跑一次（schtasks 任务名 "MWI-CN sync"）。
日志：同目录 sync.log
"""
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import patch_cn  # noqa: E402

SECRETS = r'C:\Users\Wez\.pi\agent\secrets.json'
REPO = 'wwwe-stack/wewe'
PATH = 'mwi-cn/MWI-Shopping-List-and-Crafting-Helper-CN.user.js'
LOG = os.path.join(HERE, 'sync.log')


def log(msg):
    line = time.strftime('%Y-%m-%d %H:%M:%S ') + msg
    print(line)
    try:
        with open(LOG, 'a', encoding='utf-8') as f:
            f.write(line + '\n')
    except OSError:
        pass


def gh(method, url, body=None):
    tok = json.load(open(SECRETS, encoding='utf-8'))['github']['token']
    headers = {'Authorization': 'Bearer ' + tok, 'User-Agent': 'pi-mwi-sync'}
    data = None
    if body is not None:
        headers['Content-Type'] = 'application/json'
        data = json.dumps(body).encode('utf-8')
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    return json.load(urllib.request.urlopen(req, timeout=60))


def main():
    log('--- start ---')
    try:
        upstream = patch_cn.load(None)
    except Exception as e:  # noqa: BLE001
        log('FAIL fetch upstream: %r' % (e,))
        return 1
    ver = next((l.strip() for l in upstream.splitlines()
                if l.startswith('// @version')), '?')
    log('upstream %s (%d bytes)' % (ver, len(upstream)))

    try:
        patched = patch_cn.patch(upstream)
    except SystemExit as e:
        log('FAIL patch: %s' % e)
        return 1

    api = 'https://api.github.com/repos/%s/contents/%s' % (REPO, PATH)
    try:
        cur = gh('GET', api)
        cur_text = base64.b64decode(cur['content']).decode('utf-8')
    except urllib.error.HTTPError as e:
        log('FAIL read remote: %s %s' % (e.code, e.read().decode()[:200]))
        return 1

    if cur_text == patched:
        log('no change (remote already up to date)')
        return 0

    body = {
        'message': 'mwi-cn: sync upstream %s' % ver.replace('// @version', '').strip(),
        'content': base64.b64encode(patched.encode('utf-8')).decode('ascii'),
        'sha': cur['sha'],
    }
    try:
        gh('PUT', api, body)
    except urllib.error.HTTPError as e:
        log('FAIL push: %s %s' % (e.code, e.read().decode()[:200]))
        return 1
    log('pushed (%d bytes)' % len(patched))
    try:
        purge = 'https://purge.jsdelivr.net/gh/wwwe-stack/wewe@main/' + PATH
        urllib.request.urlopen(purge, timeout=30).read()
        log('purged jsdelivr cache')
    except Exception as e:  # noqa: BLE001
        log('purge failed: %r' % (e,))
    return 0


if __name__ == '__main__':
    sys.exit(main())
