#!/usr/bin/env python3
import argparse, os
from playwright.sync_api import sync_playwright

p = argparse.ArgumentParser()
p.add_argument('--base-url', default='http://127.0.0.1:3666')
p.add_argument('--username', default='admin')
p.add_argument('--password', default=os.environ.get('SMOKE_PASSWORD', ''))
p.add_argument('--routes', default='/system/dict,/infra/job,/system/messages/robot-group/webhook,/infra/file/file')
p.add_argument('--screenshot-dir', default='/tmp/yudao-upgrade-ui')
args = p.parse_args()
if not args.password:
    raise SystemExit('SMOKE_PASSWORD or --password required')
os.makedirs(args.screenshot_dir, exist_ok=True)
errors, failed = [], []

def check(name, ok, detail=''):
    print(('PASS ' if ok else 'FAIL ') + name + (f' ({detail})' if detail else ''))
    if not ok: failed.append(name)

def close_dialog():
    cancel = page.locator('.el-dialog:visible button:has-text("取消")')
    if cancel.count(): cancel.first.click()
    else: page.keyboard.press('Escape')
    page.wait_for_timeout(500)

with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True)
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(args.base_url + '/login', wait_until='networkidle')
    form = page.locator('form.login-form:visible')
    form.locator('input[placeholder="请输入用户名"]').fill(args.username)
    form.locator('input[placeholder="请输入密码"]').fill(args.password)
    form.locator('button:has-text("登录")').first.click()
    page.wait_for_url(lambda u: '/login' not in u, timeout=15000)
    page.wait_for_timeout(2000)
    check('login + home', page.locator('.el-menu').count() > 0, page.url)

    for route in [r.strip() for r in args.routes.split(',') if r.strip()]:
        name = route.strip('/').replace('/', '-') or 'home'
        page.goto(args.base_url + route, wait_until='networkidle')
        page.wait_for_timeout(1200)
        page.screenshot(path=f'{args.screenshot_dir}/{name}.png', full_page=True)
        ok = page.locator('.el-table, .el-form, .el-card').count() > 0
        check(f'page {route}', ok, page.url)
        add = page.locator('button:has-text("新增")')
        if add.count():
            add.first.click(); page.wait_for_timeout(700)
            check(f'dialog {route}', page.locator('.el-dialog:visible').count() > 0)
            close_dialog()
    browser.close()

if errors:
    print('CONSOLE ERRORS:', len(errors))
    for e in errors[:20]: print(' ', e[:200])
    failed.append('console')
print('UI RESULT:', 'PASS' if not failed else 'FAIL')
raise SystemExit(0 if not failed else 1)
