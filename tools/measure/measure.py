"""按场景测量进程树内存或启动到就绪的耗时。"""
import argparse
import math
import os
import select
import statistics
import subprocess
import time

from system_stats import snapshot, report

GROUPS = ("客户端", "自有服务", "引擎", "预览", "编译")
NAMES = {
    "自有服务": {"matai-service", "codedesk-service"},
    "引擎": {"claude", "codex", "agy", "dsh"},
    "预览": {"matai-preview", "codedesk-preview", "vite"},
    "编译": {"cargo", "rustc", "clang", "clang++", "swiftc", "xcodebuild", "make"},
}


def memory(root, overrides):
    # 不采集命令行或环境变量，避免读取登录信息。
    rows = subprocess.check_output(
        ["/bin/ps", "-axo", "pid=,ppid=,rss=,ucomm="], text=True, errors="replace")
    children = {}
    processes = {}
    for line in rows.splitlines():
        pid, parent, rss, *name = line.split(None, 3)
        children.setdefault(int(parent), []).append(int(pid))
        processes[int(pid)] = (int(rss), name[0].lower() if name else "")
    missing = ({root} | overrides.keys()) - processes.keys()
    if missing:
        raise ValueError(f"找不到进程 {sorted(missing)}，请核对进程号")
    totals = dict.fromkeys(GROUPS, 0)
    seen = set()
    # 指定的进程可独立于主树。按进程号去重，子进程默认沿用父类。
    pending = [(root, GROUPS[0]), *((pid, group) for pid, group in overrides.items())]
    while pending:
        pid, group = pending.pop()
        if pid in seen or pid == os.getpid():
            continue
        seen.add(pid)
        rss, name = processes[pid]
        if pid in overrides:
            group = overrides[pid]
        elif pid != root:
            group = next((g for g, names in NAMES.items() if name in names), group)
        totals[group] += rss
        pending.extend((child, group) for child in children.get(pid, []))
    totals["合计"] = sum(totals.values())
    return {key: value / 1024 for key, value in totals.items()}


def startup(command, timeout):
    # 探针首次写出 READY 表示可用，须自行退出，避免上轮残留干扰下一轮。
    start = time.monotonic()
    child = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    try:
        with child.stdout:
            data = b""
            while b"\n" not in data:
                remaining = start + timeout - time.monotonic()
                if remaining <= 0 or not select.select([child.stdout], [], [], remaining)[0]:
                    raise ValueError("等待就绪超时，请检查探针或调整时限")
                block = os.read(child.stdout.fileno(), 256)
                if not block or len(data) > 256:
                    raise ValueError("未收到就绪信号，请检查探针")
                data += block
            elapsed = (time.monotonic() - start) * 1000
            if data.splitlines()[0] != b"READY":
                raise ValueError("探针首行应为 READY，请检查输出")
            if child.wait(timeout=timeout):
                raise ValueError("探针退出异常，请检查启动命令")
        return {"启动 (ms)": elapsed}
    except subprocess.TimeoutExpired:
        raise ValueError("探针就绪后未按时退出，请检查退出逻辑") from None
    finally:
        if child.poll() is None:
            child.kill()
            child.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scene", required=True, help="本轮场景名称")
    modes = parser.add_subparsers(required=True, dest="mode")
    mem = modes.add_parser("memory", help="连续采集 5 次 RSS")
    mem.add_argument("pid", type=int)
    mem.add_argument("--interval", type=float, default=1)
    mem.add_argument("--group", action="append", default=[], metavar="类别=进程号")
    launch = modes.add_parser("startup", help="重复启动 5 次自退出探针")
    launch.add_argument("--timeout", type=float, default=30)
    launch.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    mapping = {}
    if args.mode == "memory":
        if args.pid <= 0 or args.pid == os.getpid() or not 0 <= args.interval < math.inf:
            parser.error("请填写有效的应用进程号和非负采样间隔")
        for item in args.group:
            group, _, raw = item.partition("=")
            if group not in GROUPS or not raw.isdecimal() or int(raw) <= 0 or int(raw) in mapping:
                parser.error("请指定唯一进程号，格式为 类别=进程号，类别可选 " + "、".join(GROUPS))
            mapping[int(raw)] = group
    elif not args.command or not 0 < args.timeout < math.inf:
        parser.error("请提供启动命令和正数时限")

    print("场景", args.scene, "RSS (MiB)" if args.mode == "memory" else "启动计时")
    before = snapshot()
    samples = []
    for i in range(5):
        if args.mode == "memory":
            if i:
                time.sleep(args.interval)
            samples.append(memory(args.pid, mapping))
        else:
            samples.append(startup(args.command, args.timeout))
    after = snapshot()
    print("指标 | 1 | 2 | 3 | 4 | 5 | 中位数 | 最大值")
    for key in samples[0]:
        values = [sample[key] for sample in samples]
        print(key, *(f"{x:.3f}" for x in [*values, statistics.median(values), max(values)]), sep=" | ")
    report(before, after)


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.SubprocessError, ValueError) as error:
        raise SystemExit(f"本轮无有效汇总，请检查测量条件后重试。{error}")
