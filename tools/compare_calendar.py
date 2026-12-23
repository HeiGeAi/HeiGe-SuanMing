#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""升级 lunar_python 前的新旧对拍。

回归测试通过不等于排盘结果没变。本工具用固定随机种子取样，再补上每个节气交接时刻的前后一秒，
把两个版本的四柱、起运、大运、节气和闰月结果逐条比较。

用法（两个虚拟环境分别装旧版和新版 lunar_python）：
    旧环境/bin/python tools/compare_calendar.py dump old.json
    新环境/bin/python tools/compare_calendar.py dump new.json
    python3 tools/compare_calendar.py diff old.json new.json

diff 有差异时退出码为 1。差异可能是上游修正了错误，需要人工核对历书后再决定是否升级。
"""

import argparse
import json
import random
import sys
from datetime import datetime, timedelta

SEED = 20261223
YEAR_FIRST, YEAR_LAST = 1900, 2100


def _chart(y, m, d, h, mi, s):
    from lunar_python import Solar

    lunar = Solar.fromYmdHms(y, m, d, h, mi, s).getLunar()
    eight = lunar.getEightChar()
    row = [lunar.toString(), lunar.getMonth(), lunar.getDay()]
    for sect in (1, 2):
        eight.setSect(sect)
        row += [eight.getYear(), eight.getMonth(), eight.getDay(), eight.getTime()]
    row += [eight.getMingGong(), eight.getShenGong(), eight.getTaiYuan(),
            eight.getYearXunKong(), eight.getDayXunKong()]
    for gender in (0, 1):
        yun = eight.getYun(gender)
        row += [yun.getStartYear(), yun.getStartMonth(), yun.getStartDay(),
                yun.getStartSolar().toYmd(), [item.getGanZhi() for item in yun.getDaYun()]]
    for jie in (lunar.getPrevJieQi(True), lunar.getNextJieQi(True)):
        row += [jie.getName(), jie.getSolar().toYmdHms()]
    return row


def _record(func, *args):
    try:
        return func(*args)
    except Exception as exc:  # 异常本身也是要比较的结果
        return "ERR {}: {}".format(type(exc).__name__, exc)


def collect(samples):
    from lunar_python import LunarYear, Solar

    rnd = random.Random(SEED)
    out = {}
    for _ in range(samples):
        moment = (rnd.randint(YEAR_FIRST, YEAR_LAST), rnd.randint(1, 12), rnd.randint(1, 28),
                  rnd.randint(0, 23), rnd.randint(0, 59), rnd.randint(0, 59))
        out["随机 {}".format(moment)] = _record(_chart, *moment)
    for year in range(YEAR_FIRST, YEAR_LAST + 1):
        table = Solar.fromYmd(year, 6, 1).getLunar().getJieQiTable()
        for name, solar in table.items():
            out["节气 {} {}".format(year, name)] = solar.toYmdHms()
            base = datetime(solar.getYear(), solar.getMonth(), solar.getDay(),
                            solar.getHour(), solar.getMinute(), solar.getSecond())
            for offset in (-1, 1):
                t = base + timedelta(seconds=offset)
                out["交接 {} {} {:+d}秒".format(year, name, offset)] = _record(
                    _chart, t.year, t.month, t.day, t.hour, t.minute, t.second)
        lunar_year = LunarYear.fromYear(year)
        out["闰月 {}".format(year)] = lunar_year.getLeapMonth()
        out["月表 {}".format(year)] = [
            [m.getYear(), m.getMonth(), m.getDayCount(), m.getFirstJulianDay()]
            for m in lunar_year.getMonths()]
    return out


def cmd_dump(args):
    data = collect(args.samples)
    with open(args.output, "w", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False)
    errors = sum(1 for v in data.values() if isinstance(v, str) and v.startswith("ERR "))
    print("已写出 {} 条，其中异常 {} 条：{}".format(len(data), errors, args.output))
    return 0


def cmd_diff(args):
    with open(args.old, encoding="utf-8") as handle:
        old = json.load(handle)
    with open(args.new, encoding="utf-8") as handle:
        new = json.load(handle)
    changed = [key for key in sorted(set(old) | set(new)) if old.get(key) != new.get(key)]
    print("共比较 {} 条，差异 {} 条".format(len(set(old) | set(new)), len(changed)))
    for key in changed[:args.show]:
        print("\n{}\n  旧 {}\n  新 {}".format(key, old.get(key), new.get(key)))
    return 1 if changed else 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="lunar_python 升级前的新旧结果对拍")
    sub = parser.add_subparsers(dest="command")
    sub.required = True
    dump = sub.add_parser("dump", help="用当前环境的 lunar_python 写出结果")
    dump.add_argument("output")
    dump.add_argument("--samples", type=int, default=12000, help="随机时刻数量，默认 12000")
    dump.set_defaults(func=cmd_dump)
    diff = sub.add_parser("diff", help="比较两份结果，有差异时退出码为 1")
    diff.add_argument("old")
    diff.add_argument("new")
    diff.add_argument("--show", type=int, default=20, help="最多展示多少条差异，默认 20")
    diff.set_defaults(func=cmd_diff)
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
