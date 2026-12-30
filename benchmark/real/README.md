# TraceLens Real-1 · GitHub 历史故障评测

**结论**　没有发现对四个项目稳定有效的改进。固定权重只在主窗口略高，自适应与 Ochiai 并列。建议保持默认 Ochiai，同时提供固定权重及自适应作为实验选项。

## 从提交到有效样本

从 GitHub 人工选取同时有业务代码和测试变动的小型 Python 修复，以复现条件和工作量选样。不是随机抽样。清单 manifest.json 保存上游项目、三份完整 SHA、测试路径、pytest 选择表达式与提交主题。测试在 Windows、Python 3.11.13、pytest 8.4.2、Git 2.55 上完成。各仓库独立，用临时目录导出源码与原测试文件，禁用第三方 pytest 插件自动加载和 conftest，使用原测试内容，文件名统一为 test_case.py。未执行整仓 CI。humanize 在源码导出缺少打包元数据时补入仅用于导入的固定版本占位，不改业务函数。

|上游|候选|故障版失败且修复版通过|进入主评测|
|---|---:|---:|---:|
|[humanize](https://github.com/python-humanize/humanize)|7|7|5|
|[more-itertools](https://github.com/more-itertools/more-itertools)|9|9|8|
|[inflection](https://github.com/jpvanhal/inflection)|3|3|3|
|[schedule](https://github.com/dbader/schedule)|4|3|1|
|合计|23|22|17|

排除项不补零。H06、M09 只插入新行，H07 更改的 else 没有独立可执行行。S01 的目标测试在旧版已经全通过。S02 和 S04 的较早版本无法导入测试需要的 repeat 或 ScheduleError。S01、S04 还存在其他不满足条件的情况。详见 metrics.csv。

## 评测方法

1. 设修复提交为 F，第一父提交 B 是故障版，B 沿第一父链回退 30 次提交为预先选定的历史基准 A。A 并非已经验证正确的版本，30 也不表示恰好引入了该故障。
2. 固定 F 的同一组测试，分别在三个快照上执行。主评测要求同一组测试可收集，B 有通过和失败用例，F 全部通过，且旧侧可定位。计分集 B 共执行 384 条次，344 通过，40 失败；F 的同组 384 条次均通过。不同修复可复用相同测试，统计单位为修复提交。
3. pytest 仅在测试调用阶段用 sys.settrace 记录库内 Python 行，按每条用例每行至多一次计算。候选行限定为至少一次被失败用例执行的生产行。仅用 A→B 的 Git 差异和 A、B 的测试结果，计算 Ochiai、改动标志、固定 ×1.35 和自适应 ×(1+0.35×新增失败比例)。配置沿用合成实验，不对真实集调参。
4. F 的生产补丁只用于标注，不参与可疑度打分。反向比较 F→B，取故障版中被删除或替换且 CPython 提供可执行行号的位置。该标签是修复位置代理，可能含附带重构，不能保证精确代表根因。测试来自修复提交，属于历史回放，不是修复前的在线预测。
5. 对多行标注取第一条命中的排名。若最佳相关并列组前有 a 行，组内 n 行中 m 行相关，则最早命中第 a+j 名的概率为 C(n−j,m−1)/C(n,m)。对该分布计算 Top-1、Top-3 与倒数排名期望。标注全部未被覆盖时为零。每条提交权重相同。

## 结果

|方法|Top-1|Top-3|MRR|
|---|---:|---:|---:|
|Ochiai|23.42%|46.06%|0.4039|
|仅改动|15.24%|40.29%|0.3406|
|固定 35%|23.69%|46.70%|0.4051|
|自适应|23.42%|46.06%|0.4039|

仅两项出现新增失败。H01 的正确修复行本来就排第一，I02 也没有改变命中排名。其余 15 项中自适应自动退回 Ochiai。9 个单行标签案例里，固定与 Ochiai 的 MRR 分别为 0.4442 和 0.4445。

固定权重在 [H04](https://github.com/python-humanize/humanize/commit/e46732ed235019682b7bfc6c44443e247b332e95) 将首个相关位置从并列 2–9 提至并列 1–5。其他 16 项中 M02、I03、S03 下降，13 项不变。若去掉 H04，固定法的平均 MRR 反而比 Ochiai 低 0.0131。这个观察只用于说明不稳定性，不据此剔除 H04。

|回退提交数|共同样本数|Ochiai MRR|固定 MRR|自适应 MRR|
|---|---:|---:|---:|---:|
|10|17|0.4039|0.3983|0.4039|
|30|17|0.4039|0.4051|0.4039|
|60|17|0.4039|0.4033|0.4039|

10、60 为探索性复核，不替换主结果。主评测重新运行，测试状态和逐行覆盖一致。主结果由独立 TypeScript 路径交叉核对 Ochiai。样本量有限，项目分布不均，未验证复杂异步 Agent、跨服务故障或生产负载。不要将合成实验的提升直接写成真实项目上的结论。

## 本机使用和复现
本机网页 http://127.0.0.1:18084/runs#real 。metrics.csv 有 68 行计分结果及 6 行排除记录。traces.json 保存三个版本的用例状态及覆盖。results.json 含排名区间、候选证据和汇总。windows.json 含共同窗口数据。
从项目或解压目录根运行。仅复核保存的测量值时用 Python 3.11 执行 python -B -m unittest test_real，不联网。完整重放需要 Git 及网络获取上游源码。先核对清单与代码，建议在隔离环境执行。下列命令使用 Windows PowerShell，已有环境可跳过安装。
~~~powershell
py -3.11 -m venv local/real-env
$py = '.\local\real-env\Scripts\python.exe'
& $py -m pip install -r benchmark/real/requirements.txt
& $py -B -m benchmark.real.fetch
& $py -B -m benchmark.real.reproduce
& $py -B -m benchmark.real.evaluate
& $py -B -m benchmark.real.windows
& $py -B -m unittest test_real
~~~
已有缓存位于 local/real，不要提交上游仓库或虚拟环境。此处不分发上游源码。单独重跑一项可使用 reproduce H04。前端在主项目内执行 cd frontend、node build.mjs 后刷新。
