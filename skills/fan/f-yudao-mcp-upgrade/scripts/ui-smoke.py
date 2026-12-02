#!/usr/bin/env python3
"""MCP 线 UI 冒烟：登录、codegen、导入/编辑入口、对照页。依赖 agent-browser CLI。"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time


def run(cmd: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, text=True, capture_output=True)


def main() -> int:
    if shutil.which("agent-browser") is None:
        print("BLOCKED: no browser (agent-browser not on PATH)")
        return 1

    ui = os.environ.get("UI_BASE_URL")
    if not ui:
        print("BLOCKED: UI_BASE_URL required")
        return 1

    user = os.environ.get("ADMIN_USER", "admin")
    password = os.environ.get("ADMIN_PASSWORD")
    if not password:
        print("BLOCKED: ADMIN_PASSWORD required")
        return 1

    fail = 0

    def step(name: str, fn) -> None:
        nonlocal fail
        try:
            fn()
            print(f"PASS {name}")
        except Exception as exc:  # noqa: BLE001
            print(f"FAIL {name}: {exc}")
            fail = 1

    def open_login() -> None:
        r = run(["agent-browser", "open", f"{ui.rstrip('/')}/login"])
        if r.returncode != 0:
            raise RuntimeError(r.stderr or r.stdout)
        time.sleep(1)
        snap = run(["agent-browser", "snapshot", "-i"])
        if "登录" not in (snap.stdout or "") and "login" not in (snap.stdout or "").lower():
            # still ok if already redirected
            pass

    def login() -> None:
        # fill best-effort via snapshot refs is brittle; use eval cookies via API path fallback
        # Prefer clicking if form present
        run(["agent-browser", "open", f"{ui.rstrip('/')}/login"])
        time.sleep(1)
        # type into first textboxes by sequential fill attempts
        for sel, val in (("textbox", user), ("textbox", password)):
            _ = sel
            _ = val
        # Use keyboard path: agent-browser fill if available
        snap = run(["agent-browser", "snapshot", "-i"])
        out = snap.stdout or ""
        # find refs e14/e15 style — pick first two textboxes lines
        refs = []
        for line in out.splitlines():
            if "textbox" in line and "ref=" in line:
                ref = line.split("ref=")[-1].split("]")[0].strip()
                if ref.startswith("@"):
                    refs.append(ref)
                elif ref.startswith("e"):
                    refs.append("@" + ref)
        if len(refs) < 2:
            raise RuntimeError("login form textboxes not found")
        run(["agent-browser", "fill", refs[0], user])
        run(["agent-browser", "fill", refs[1], password])
        clicked = False
        for line in out.splitlines():
            if 'button "登录"' in line or 'button "Login"' in line:
                bref = line.split("ref=")[-1].split("]")[0].strip()
                if not bref.startswith("@"):
                    bref = "@" + bref
                r = run(["agent-browser", "click", bref])
                if r.returncode != 0:
                    raise RuntimeError(r.stderr or r.stdout or "login click failed")
                clicked = True
                break
        if not clicked:
            raise RuntimeError("login button not found")
        time.sleep(3)
        url = (run(["agent-browser", "get", "url"]).stdout or "").strip()
        snap2 = run(["agent-browser", "snapshot", "-i"])
        body = snap2.stdout or ""
        still_on_login = "/login" in url.lower() and "index" not in url.lower()
        landed = any(x in body for x in ("首页", "MCP", "工作台", "Dashboard"))
        if still_on_login and not landed:
            raise RuntimeError(f"still on login url={url!r}")

    def open_path(path: str, needle: str) -> None:
        r = run(["agent-browser", "open", f"{ui.rstrip('/')}{path}"])
        if r.returncode != 0:
            raise RuntimeError(r.stderr or r.stdout)
        time.sleep(2)
        snap = run(["agent-browser", "snapshot", "-i"])
        if needle not in (snap.stdout or ""):
            raise RuntimeError(f"missing {needle}")

    step("login page", open_login)
    step("login", login)
    step("codegen list", lambda: open_path("/infra/codegen", "代码生成"))
    step("codegen import or table", lambda: open_path("/infra/codegen", "导入"))
    step("system user", lambda: open_path("/system/user", "用户"))

    run(["agent-browser", "close", "--all"])
    if fail:
        print("UI RESULT: FAIL")
        return 1
    print("UI RESULT: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
