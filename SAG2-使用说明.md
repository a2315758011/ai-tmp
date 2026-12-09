# ai-tmp 本地 SAG2 检索层

## 1. 目标与边界

本工具为公开仓库 a2315758011/ai-tmp 增加可选的本地 SAG2 多跳检索能力，不改变仓库原本的文件中转职责。

- GitHub ai-tmp 继续负责公开文件存储、跨 AI 交接与分享。
- SAG2 只在本机建立 SQLite FTS5 索引；索引数据库默认放在 %LOCALAPPDATA%\ai-tmp-sag2\，不会提交到 GitHub。
- 索引阶段不调用模型、不上传原文。
- 检索阶段调用配置的 JEV 服务，对候选证据进行判断；被判断的候选片段会发送给该服务。服务商可能收费，费用取决于账户和服务商。
- 保留现有 30 天清理参考、25MB 单文件限制、顶层文件结构和公开安全红线。SAG2 不负责自动删除文件，也不替代正式仓库。

官方实现：Zleap-AI/SAG-Benchmark/sag2，MIT License。运行时从 GitHub raw 固定下载上游提交 bb7f82751ba1576219f9d9ebd021128603d130c3，并逐文件校验 SHA256，避免随上游变动或下载损坏而产生不可复现的行为。

## 2. 检索流程

问题 → BM25 初筛 → JEV 判断必要证据 → 从证据提取扩展词 → 再检索 → 重新评分与多样性排序

索引使用 SQLite FTS5 和官方 SAG2 排序扩展。原文保留在仓库文件中；SQLite 保存全文索引、路径、哈希、偏移和统计信息，检索时按偏移回读原文。索引不会把源文件正文作为普通表字段复制一份。

## 3. Windows 快速开始

前置条件：
- Python 3.11 x64 或更高版本。
- Git（用于克隆/更新 ai-tmp 本地副本；SAG2 引擎本身通过固定提交的 GitHub raw 文件下载，不依赖 git clone）。
- Visual Studio C++ Build Tools（x64）。工具会尝试自动定位 vcvars64.bat 并启动编译环境。
- 能访问 raw.githubusercontent.com、PyPI 和 openaipublic.blob.core.windows.net。首次使用会获取官方 SAG2 源码、Python 依赖和 tokenizer 文件。

在本地克隆的 ai-tmp 仓库根目录打开终端：

\`\`\`powershell
python --version
python ai-tmp-sag2.py setup
python ai-tmp-sag2.py smoke
python ai-tmp-sag2.py index
python ai-tmp-sag2.py status
\`\`\`

smoke 使用本地确定性测试服务，不会调用 OpenRouter，也不会产生 JEV 费用。它验证官方 SAG2 索引、BM25、证据评分接口和跨文件扩展检索链路。

## 4. 配置真实 JEV 检索

在本机创建文件：

%LOCALAPPDATA%\ai-tmp-sag2\.env

内容示例：

\`\`\`dotenv
OPENROUTER_API_KEY=在本机填写自己的密钥
JEV_BASE_URL=https://openrouter.ai/api/alpha/decisions
JEV_MODEL=typesafe/jev-1.13
\`\`\`

不要把这个文件放进仓库，不要把密钥发到聊天或交接文件。

然后运行：

\`\`\`powershell
python ai-tmp-sag2.py search "查找与某个项目最近一次交接有关的文件"
\`\`\`

可选参数：

\`\`\`powershell
python ai-tmp-sag2.py search "问题" --top-k 10 --candidate-k 100 --seed-k 10 --max-hops 2
\`\`\`

- max-hops 0：只做初始检索和证据判断。
- max-hops 1：增加一轮证据扩展。
- max-hops 2：官方默认的两轮扩展。
- 结果包含文件路径、行号、GitHub 文件链接、证据分数和检索轨迹。

## 5. 仓库同步与索引更新

先用 Git 将本地 ai-tmp 工作副本更新到最新版本，再执行 index 或 search。每次索引前都会扫描支持的文本文件并计算哈希；文件变化后官方索引会自动重建。无需手动清空数据库。

默认索引文本格式包括 Markdown、TXT、JSON/JSONL、YAML、TOML、Python、JS/TS、HTML/CSS、SQL、CSV、XML、日志和常见脚本。

默认跳过：
- .git、隐藏目录、虚拟环境、缓存、构建产物和 node_modules。
- .env、凭据/密钥类文件名。
- 大于 25MB 的文件、空文件和非 UTF-8 文本。

索引数据库位于本机缓存目录，不在 ai-tmp 仓库内。可通过 --cache-dir 更改位置。

## 6. 其他系统或网络受限时

如果自动获取 SAG2 上游源码失败，可手动下载官方仓库，并将 --engine-dir 指向其中的 sag2/scripts 目录：

\`\`\`powershell
python ai-tmp-sag2.py --engine-dir "D:\tools\SAG-Benchmark\sag2\scripts" smoke
python ai-tmp-sag2.py --engine-dir "D:\tools\SAG-Benchmark\sag2\scripts" --repo-path "." index
python ai-tmp-sag2.py --engine-dir "D:\tools\SAG-Benchmark\sag2\scripts" --repo-path "." search "问题"
\`\`\`

首次使用仍需安装依赖：

\`\`\`powershell
python -m pip install aiohttp jieba pyuca regex tiktoken python-dotenv
\`\`\`

Linux/macOS 需要可用的 C 编译器；Windows 需要 MSVC x64 C++ 工具链。

## 7. 隐私、成本与已知限制

- index 不调用模型；search 会向 JEV 发送候选段落，按服务商规则计费。
- 本工具不上传索引数据库、不上传 .env，也不自动把搜索结果写回仓库。
- ai-tmp 是公开仓库，上传前仍必须遵守原 README 的敏感信息红线。不要把私人聊天、凭据、个人资料或未公开业务数据放进公开仓库。
- 这是检索增强，不是事实源。结果必须回到原文件核对；交接包不能取代正式项目状态和源码。
- SAG2 官方基准分数不代表本仓库语料的实测准确率。中文/中英混合文件的表现需要由实际使用者独立评测。
- 本地索引只针对当前本地克隆目录；远端更新后先 git pull，再索引/检索。

## 8. 上游与许可

- 上游项目：<https://github.com/Zleap-AI/SAG-Benchmark>
- SAG2 源码目录：<https://github.com/Zleap-AI/SAG-Benchmark/tree/main/sag2>
- 固定源码提交：bb7f82751ba1576219f9d9ebd021128603d130c3
- 许可：MIT，版权和许可声明随上游源码保留。
