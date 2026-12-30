# 本地 PR 分析

用一次真实运行的 [Markdown 摘要](summary.md) 和 [JSON 报告](report.json) 了解输出。JSON 可以导入工作台的「本地项目回归」。示例是独立仓库两次提交的模拟，提交只存在于创建它的本机。

## 复现

在 TraceLens 根目录使用 Python 3.11、Git、pytest 8.4.2。运行 python -B verify_pr.py 会在临时目录创建运费仓库，验证正反向对比、错误处理和工作区完整性。已有本地示例可用以下命令，输出目录每次需要使用新名称。

~~~powershell
local\real-env\Scripts\python.exe -B pr_analysis.py local/runner/parcel-demo --base HEAD~1 --head HEAD --tests . --out local/pr-run-01
~~~

分析自己的项目时改用安装了该项目测试依赖的解释器。两个提交都要已存在于目标仓库，推荐使用完整 SHA。默认范围是 tests，--tests 可以指定多个相对路径。程序用 git archive 复制两个版本，在临时目录运行代码，以行覆盖选测，必要时全量回退，再依据完整结果判定。运行器只转交基础环境变量，关闭 pytest 外部插件自动加载。只运行受信任的项目，临时目录不提供操作系统级隔离。

|退出码|含义|
|---|---|
|0|目标全部通过，基准用例均保留|
|1|目标有失败，或基准中的用例消失，需要检查|
|2|参数、版本或测试执行发生错误，无法完成验证|

输出包含 summary.md、成功完成分析时的 report.json 和执行过测试时的 pytest.log。日志可能包含路径和断言内容，默认保留在运行目录。输出目录已存在或位于目标仓库内时会直接拒绝，原报告保持原样。复核会额外执行测试，首轮选中数仅描述选择结果。

## 可选工作流模板

[tracelens.yml](tracelens.yml) 位于 examples/pr，不会自动触发。模板面向受信任的 Python 项目，假设目标仓库根有 requirements.txt 和 tests。若未来启用，先将以下文件放在目标项目的 tools/tracelens 下并保留相对目录，确保基准分支已有工具。按目标项目依赖调整安装步骤。

- pr_analysis.py、local_run.py
- benchmark/__init__.py、benchmark/semantic/__init__.py
- benchmark/semantic/worker.py、benchmark/semantic/scoring.py

模板分别检出基准和目标 SHA。运行入口来自基准版，本地 Git fetch 将基准对象补入临时检出目录。权限为 contents: read，检出后不保留凭据。摘要进入任务总结，失败退出码保留。没有 PR 评论、推送和模型调用。工作流仅完成 actionlint 静态检查，实际托管环境有待验证。
