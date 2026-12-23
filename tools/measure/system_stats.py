"""macOS 整机快照。只读取统计值，不模拟内存压力。"""
import re
from subprocess import check_output


def snapshot():
    def read(*cmd):
        return check_output(cmd, text=True, timeout=10)

    pressure = read("/usr/bin/memory_pressure")
    vm = read("/usr/bin/vm_stat")
    swap = read("/usr/sbin/sysctl", "-n", "vm.swapusage")
    free = re.search(r"free percentage:\s*(\d+)%", pressure)
    used = re.search(r"used\s*=\s*([\d.]+)([KMGT])", swap)
    pages = dict(re.findall(r"^([^:\n]+):\s*(\d+)\.", vm, re.M))
    if not free or not used or "Pages free" not in pages:
        raise ValueError("无法解析整机数据，请检查 macOS 统计命令的输出")
    return {
        "memory_pressure 可用比例 (%)": int(free[1]),
        "swap 已用 (MiB)": float(used[1]) * 1024 ** ("KMGT".index(used[2]) - 1),
        **{f"vm_stat {key}": int(value) for key, value in pages.items()},
    }


def report(before, after):
    print("整机指标 | 前 | 后 | 变化")
    for key, start in before.items():
        end = after[key]
        print(f"{key} | {start} | {end} | {end-start:+.2f}")
