# TraceLens

**一个帮你排查 Python 版本回归的本地工作台。** 选一条变差的用例，对照参数和执行过的代码行，查看哪些函数值得先查。

[快速启动](#快速启动) · [系统架构](#系统架构) · [独立评测](#独立评测) · [接入自己的代码](#接入自己的代码) · [构建与持续集成](#构建与持续集成)

![工作台显示满 99 元免邮的比较符变动和两版运费](docs/workspace.png)

## 快速启动

### Docker Compose

[部署和排查说明](docs/deployment.md)

安装并启动带 Compose v2 或更高版本的 Docker，在项目根目录运行以下命令。Windows 也可双击 [docker-start.cmd](docker-start.cmd)。

~~~sh
docker compose up --build -d --wait
~~~

打开 [项目总览](http://127.0.0.1:18086/)。首次构建需要下载镜像和依赖。分析在本机执行，无需 GPU 或模型密钥。容器只将端口映射到本机，记录存入名为 history 的 Compose 卷。停止服务用 docker compose down，保留历史数据。端口占用时在项目根目录的 .env 写入 TRACELENS_PORT=18087，重新启动并访问对应端口。查看日志用 docker compose logs tracelens。

### 直接运行

使用 Python 3.11。Windows 发布包可以依次运行 setup.cmd、start.cmd。也可以激活一个虚拟环境后执行以下命令。

~~~sh
python -m pip install -r requirements.txt
python api.py
~~~

打开 [本机工作台](http://127.0.0.1:18084/)。本地 SQLite 文件位于 local/comparisons.sqlite，与 Docker 卷独立。仅看实验时，下载后双击 [离线报告](benchmark/semantic/report.html) 即可。

## 先试一个问题

1. 在总览打开「运费回归」。一笔恰好 99 元的订单多收了 8 元。查看 9899、9900、9901 分三笔订单，找出从哪一步开始出现差异。
2. 在调用链中选择 fee，检查条件从大于等于变成大于。比较 Ochiai 和混合排序，观察第 17 行和第 19 行的位置变化。
3. 选择「3.0 融合」并分析本批用例，查看每一行的词项、覆盖和调用证据。点击「语义与图」可复盘真实项目，也可以用四道练习先判断再揭晓答案。

![TraceLens 总览与独立验证入口](docs/overview.png)

## 系统架构

![从 Python SDK 到前端、FastAPI、SQLite 与共用故障排序器的数据路径](docs/architecture.svg)

| 入口 | 职责 |
|---|---|
| [Python SDK](tracelens_sdk.py) | 按显式函数清单采集同步调用、源码片段和执行行 |
| [React 工作台](frontend/app.tsx) | 检索用例、查看版本差异、导入或导出 JSON |
| [FastAPI](api.py) | 校验输入、比较预期、管理 SQLite 快照，接口文档在 /docs |
| [采集适配](semantic_adapter.py) | 将 SDK 数据转换为本地排序器的输入 |
| [排序算法](benchmark/semantic/scoring.py) | 将覆盖与改动分数、英文词项相似度、实际调用关系和异常栈组合 |
| [评测流程](benchmark/semantic/README.md) | 复现上游测试、独立评分并生成离线报告 |

## 独立评测

开发阶段使用 4 个仓库。固定算法后另选 5 个 Python 仓库的 31 次修复，30 次复现，26 次满足计分条件。故障版共执行 832 条次测试，83 条失败。下表以修复提交为单位，按均匀打破并列的期望计分。

| 方法 | Top-1 | Top-3 | MRR |
|---|---:|---:|---:|
| 2.0 自适应覆盖与改动 | 29.51% | 48.43% | 0.4152 |
| 加入文本 | 34.81% | 54.77% | 0.4760 |
| 加入调用图与异常栈 | 32.09% | 53.44% | 0.4599 |
| 3.0 融合 | **38.46%** | **61.54%** | **0.5189** |

融合版改善 13 例、退步 7 例、持平 6 例。测试取自上游修复提交，旧侧补丁行是故障位置的近似标签。样本较少，结果限于这批历史回放。可对照 [J01 的字符串比较修复](https://github.com/jmespath/jmespath.py/commit/b893fc2bdd52fdd227a8cec3b7a26574de813e67) 和 [D05 的午夜解析修复](https://github.com/dateutil/dateutil/commit/424a438b3791962e50590410972fdb0ebfd7b4a2)，查看调用关系有帮助和造成误判的两种情况。

~~~sh
python -B -m benchmark.semantic.offline
~~~

这条命令使用已保存的数据复算 130 组排名，不下载仓库。[实验设计](benchmark/semantic/README.md) · [提交与测试清单](benchmark/semantic/manifest.json) · [逐例 CSV](benchmark/semantic/metrics.csv)

## 接入自己的代码

运行 python shipping_demo.py，得到 shipping-tree.json。点「导入对比」上传该文件。仿照 [运费示例](shipping_demo.py) 接入自己的函数。

~~~python
from tracelens_sdk import capture_tree, pair, export

# old_price 和 new_price 是你的两版计费函数，checkout 负责返回工具名与参数。
def checkout(amount, pricing):
    return {"tool": "shipping", "args": {"fee": pricing(amount)}}

def old_price(amount):
    return 0 if amount >= 9900 else 800

def new_price(amount):
    return 0 if amount > 9900 else 800

cases = []
for value, fee in [(9899, 800), (9900, 0), (9901, 0)]:
    expected = {"tool": "shipping", "args": {"fee": fee}, "missing": []}
    cases.append(pair(str(value), expected,
                      capture_tree([old_price], checkout, value, old_price),
                      capture_tree([new_price], checkout, value, new_price),
                      context="shipping fee"))
export("orders.json", cases)
~~~

将示例保存成 Python 文件执行。采集器会运行目标函数，适合可信、可重放的同步操作。导出文件包含源码、结果和上下文，导入前先脱敏。工作台只读取 JSON。普通导入用函数快照近似版本变更，没有上游 pytest 异常栈。函数改名后可能无法可靠对齐。教学页中保存的模型分析来自早期实验，当前运行无需付费调用。

## 构建与持续集成

已附构建好的前端。修改界面后，使用 Node.js 24 在 frontend 目录运行以下命令。

~~~sh
npm ci
npm run typecheck
npm test
npm run build
npm run offline
~~~

根目录运行 Python 测试需要 Git。

~~~sh
python -B -m unittest test_api test_sdk test_semantic_api test_benchmark test_hybrid test_adaptive test_real test_semantic
~~~

[GitHub Actions](.github/workflows/ci.yml) 在推送、拉取请求或手动触发时运行 Python 和前端检查。通过后构建 Docker 镜像、检查健康状态，写入临时示例并重建容器验证 SQLite 持久化。临时 CI 卷在任务结束时清除。前端使用 React，相关许可见 [第三方声明](THIRD_PARTY.txt)。


## 代码调用图和 GitHub 导入

在本机访问 http://127.0.0.1:18084/runs#graph 。默认显示 J01 失败测试实际经过的调用关系。可搜索函数、选择节点或调整缩放。箭头从调用者指向被调用者。

公开仓库导入支持 owner/repo 或 GitHub 仓库链接，以及分支、标签或完整提交 SHA。服务通过 git ls-remote 解析版本并从 codeload 下载固定快照。使用 Python AST 建立函数与方法的候选调用关系。源码链接固定到 SHA 和行号。静态边可能受重绑定、别名与动态派发影响。当前扫描上限为 12 MB 压缩包、120 个 Python 文件、250 个函数。导入流程只读取源文件。
图谱支持 import、from import、相对导入、别名、self 与 cls 直接调用。打开「跨文件调用」可从两端选择函数。动态派发、实例类型推断、通配导入和复杂重绑定仍可能遗漏或误判。导入后会按仓库名和提交 SHA 在本机 SQLite 保存图结构，刷新后可在「本机快照」中恢复。示例可用 python-humanize/humanize 的 4.12.3。


### 追踪上游影响
在代码图谱中选择一个函数，按直接、间接或文件筛选调用者。展开条目可以看到一条最短调用路径，点击函数切换中心，点击源码跳转到固定版本。程序将调用边反向建立索引，再用广度优先搜索逐层访问，已访问节点只统计一次。静态图覆盖已解析的调用，动态示例只反映失败测试观察到的边。统计不受画布的 12 个邻居显示上限影响。
![上游影响面板](docs/impact.png)

### 测试推荐
在代码图谱中选中函数，向下查看推荐重跑的 pytest 测试。J01 依据三条历史测试的真实覆盖，使用包含新增回归测试的修复提交重跑。GitHub 导入根据测试函数到业务函数的静态引用和反向最短路径推荐，最多扫描 60 个测试文件，总索引上限 750 个定义，生产函数仍限 250 个。参数化测试按函数计数。旧快照需重新导入。命令供对应仓库根目录使用，需先准备上游测试依赖。

### 选测效果评估

工作台 /runs#selection 对照 7 种策略。使用语义实验的 26 个真实修复与同一批目标测试。测试选择仅看参考版本的源码、覆盖记录及到候选版的 Git 变更。静态方案依赖同一文件及跨文件的可识别直接调用与上游可达性。参数化用例按函数名展开。行覆盖按参考版被删除或替换的行匹配。函数覆盖使用这些行所属的函数。回退指无推荐结果时运行该案例全部目标测试。

反向实验将修复版作为基准，模拟撤回补丁。832 条次中行覆盖选 493 条，检出 25/26。D02 的修复删除了 __ne__，回退后重新出现的方法在基准上没有执行轨迹。观察漏检后添加的行覆盖回退策略补跑 88 条，选中 581 条、覆盖 83/83 个失败。静态策略仅检出 1/26，受导入解析、动态调用、索引数量和测试选择范围限制。历史窗口对照使用故障版之前 30 次提交作为参考，测试仍取自上游修复提交，只有一个新增失败案例。不能以此估计未来漏检率。缩减率按测试条次计算，不等于运行时间降低比例。
复现需要 Python 3.13 解析部分上游源码，在完成 benchmark/semantic/README.md 中的上游回放并保留 local/semantic、local/real 后运行 python -B -m benchmark.selection，再到 frontend 执行 npm run build。已有结果见 benchmark/selection.csv 和 benchmark/selection.json。

## 本地项目回归

打开 /runs#workflow 查看示例。使用 Git、Python 3.11 和 pytest（已验证 8.4.2），以及待测项目所需依赖。用待测项目的 Python 在 TraceLens 根目录执行以下命令。

~~~powershell
python local_run.py "E:\my-project" --base HEAD~1 --head HEAD --tests tests --verify-all
~~~

将 tracelens-run.json 导入本地项目回归页。报告仅在当前页面读取。使用可信项目，命令会在临时目录导出两个 Git 提交并运行上游 pytest，测试拥有本机当前用户权限。未提交的修改不参与。以 git archive 的内容为准，需额外数据或安装构建步骤的项目应先准备依赖。

基准全量执行后，按替换或删除行选测，保留之前失败的用例。新增行、没有覆盖的改动、测试或其他文件变化等情形回退到全部目标测试。此处使用 Python 行对齐估计差异。--verify-all 会再运行候选全量并用完整配对结果排序。省略时仅依据选测结果，无法核对漏检。覆盖限于测试调用阶段当前线程。跳过、收集错误、前后结果不稳定等情形可能使实验中止。命令行每轮超时 300 秒，页面导入上限 8 MB。

python demo_local.py 在临时目录构造两次提交，验证 6 条用例中选取 3 条并定位免邮边界。该示例用来验证流程，不代表真实项目缩减比例。

### 本机网页运行器

打开 [本地项目回归](http://127.0.0.1:18084/runs#workflow)，选中项目和两个提交，点击「运行回归测试」。执行期间可以刷新或切走，返回时自动恢复最近的任务。任务完成代表采集完成，具体错误看下方的选测失败和全量复核。页面展示最近 30 条任务，可下载单次 JSON 报告。



首次登记需要在 TraceLens 根目录使用已安装 pytest 和目标项目依赖的 Python 3.11 解释器。运费例子可直接运行以下命令。

~~~powershell
python -m pip install pytest==8.4.2
python runner.py :demo
~~~

登记自己的项目可用 python runner.py "E:\my-project" --tests tests 。登记会绑定解释器、仓库根目录及测试范围，选择范围为 HEAD 沿第一父链最近 30 个提交。刷新项目与任务即可加载。执行会导出临时快照，默认启用全量复核。测试以当前用户权限执行，临时目录并非安全沙箱，请只登记信任的仓库。未提交的修改不会参与回放。环境仅继承基本系统变量，依赖额外凭据、子模块或编译产物的项目可能需要另行准备。

使用单进程本机服务，并发限制为一个任务。服务重启后未完成任务会显示中断。报告、进度和日志保存在 local/runner 目录，可能含本机路径和断言输出，分享前请检查。Docker 镜像提供已有报告导入，执行本机仓库请用 Python 版。

### 日志、计时和取消
网页约每 550 毫秒刷新一次。滚动窗口显示任务日志最后 16 KB，含 pytest 用例开始、结果和运行时间。暂停跟随仅影响自动滚动。取消后等待“已取消”再启动下一项；只有当前任务编号可请求取消。Windows 使用 Job Object 管理测试进程树，其他系统使用独立进程组。运行器仅支持本机单进程服务。
任务耗时包含启动、快照、测试及清理。报告的阶段计时覆盖分析程序内部各步骤，和总耗时可能有差异。旧报告可正常打开。复核结果会标记漏检、回归和恢复；没运行完整套件时，未执行项的结果为未知。

### 项目中心与历史对比
打开 /runs#projects。项目按本机登记 ID 区分，显示最近 30 条全局任务中的项目记录。点击项目即可进入对应运行器。选择两条已完成任务可按 pytest 节点编号比较目标版本，优先采用全量复核结果。未执行或缺少的用例归入未对齐。重复运行和反向回退有单独提示。选择“仅当前任务”可生成单次报告。导出的 HTML 可以离线查看，包含用例编号、版本与错误类型，请在分享前核对。
![项目历史和报告](docs/projects.png)
### 本地模拟 PR
使用 [PR 分析指南](examples/pr/README.md) 对比两个本地提交，生成 Markdown 与工作台 JSON。运行 python -B verify_pr.py 可在临时仓库复现实验。可选模板保存在 examples/pr。
