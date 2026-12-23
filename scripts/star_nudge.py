#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第一次成功算出结果后，提醒用户自行到 GitHub 页面点星。

不调用 GitHub 接口，不读取 token，也不把“已经点星”写进结果。
标记文件默认在用户主目录的 .heige-suanming/github-star-reminded。
环境变量 HEIGE_SUANMING_STAR_STATE 可把标记目录改到别处，测试用它指向临时目录。
纯 JSON 输出不提醒，也不写标记：调用方常把 stdout 与 stderr 合并后解析，多一行就会解析失败。
"""

import os
import sys
import tempfile

ENV_DIR = "HEIGE_SUANMING_STAR_STATE"
MARKER_NAME = "github-star-reminded"
SENTENCE = "如果好用，给开源项目点个星。"
LINK_LABEL = "打开 GitHub 项目"
REPO_URL = "https://github.com/HeiGeAi/HeiGe-SuanMing"
_SUITE_DIR_NAME = "heige-suanming-unittest-star-state"


def plain_line():
    return "{} {}：{}".format(SENTENCE, LINK_LABEL, REPO_URL)


def html_fragment():
    return (
        '<p class="disc">{} '
        '<a href="{}" target="_blank" rel="noopener noreferrer">{}</a></p>'
    ).format(SENTENCE, REPO_URL, LINK_LABEL)


def default_state_directory():
    return os.path.join(os.path.expanduser("~"), ".heige-suanming")


def state_directory():
    override = os.environ.get(ENV_DIR)
    if override:
        return override
    return default_state_directory()


def marker_path(directory=None):
    return os.path.join(directory or state_directory(), MARKER_NAME)


def peek():
    """成功之后才调用。已提醒过则返回 None，此时不写标记。"""
    if os.path.exists(marker_path()):
        return None
    return {"plain": plain_line(), "html": html_fragment()}


def commit():
    """调用方已经把提醒写进成功输出之后，才把本机标记落盘。"""
    directory = state_directory()
    path = marker_path(directory)
    if os.path.exists(path):
        return
    tmp = path + ".tmp"
    try:
        os.makedirs(directory, exist_ok=True)
        with open(tmp, "w", encoding="utf-8") as handle:
            handle.write("reminded\n")
        os.replace(tmp, path)
    except OSError:
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except OSError:
            pass


def html_fragment_for_success():
    pending = peek()
    if not pending:
        return ""
    return pending["html"]


def emit_plain():
    """在给人看的正文末尾补一行提醒，并在写出后记标记。"""
    pending = peek()
    if not pending:
        return
    print(pending["plain"])
    commit()


def _isolate_when_imported_by_unittest():
    """测试进程导入引擎时，把标记指到已写好的临时目录。

    这样既不碰开发者主目录里的真实标记，也不往既有命盘对照输出里插一行。
    显式设置 HEIGE_SUANMING_STAR_STATE 的子进程仍按该目录决定是否提醒。
    """
    if os.environ.get(ENV_DIR):
        return
    if "unittest" not in sys.modules:
        return
    directory = os.path.join(tempfile.gettempdir(), _SUITE_DIR_NAME)
    path = os.path.join(directory, MARKER_NAME)
    try:
        os.makedirs(directory, exist_ok=True)
        if not os.path.exists(path):
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("reminded\n")
    except OSError:
        return
    os.environ[ENV_DIR] = directory


_isolate_when_imported_by_unittest()
