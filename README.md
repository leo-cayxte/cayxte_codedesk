# 码台 CodeDesk

在一台 Mac 上管理多个 AI 开发项目的桌面工具。名称是工作代号，以后可能会改。

**现在还没有可以安装的版本。** 项目在验证阶段，这里先公开验证用的两个小工具。免费版的代码写好后会放到这个仓库。

## 里面有什么

| 位置 | 用途 |
| --- | --- |
| `fixtures/engine-lab/` | 一个很小的网页项目，用来测试 AI 编程工具能不能按要求改文件 |
| `tools/measure/` | 测量 Mac 应用的内存占用和启动时间，每个场景测 5 次，输出中位数和最大值 |

## 怎么用

需要 macOS 和 Python 3，不用安装其他依赖。

建立一份新的测试项目，命令会打印它的位置：

```sh
python3 fixtures/engine-lab/rebuild.py
```

测量一个正在运行的应用，以访达为例：

```sh
python3 tools/measure/measure.py --scene Finder memory "$(pgrep -x Finder | head -1)"
```

测试项目里有两条测试。修改网页标题之前，其中一条会失败，这是故意的。`.env.example` 里的密钥是假的，不要换成真密钥。

## 许可

[MIT](LICENSE)
