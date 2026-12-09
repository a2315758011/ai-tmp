# SAG2 本机验证记录（2026-12-09）

## 结论

**本地安装、索引构建、英文多跳、中文多跳和敏感文件排除均已通过。** 这证明固定版本 SAG2 能在当前 Windows 工作站运行，并能为 ai-tmp 的本地克隆建立 SQLite FTS5 索引。

这不是生产 JEV 服务的端到端验收：本机没有配置 JEV `.env`，因此没有向外部模型服务发送请求，也没有产生 API 调用费用。

## 验证环境

- Windows x64
- Python 3.13.5 x64
- MSVC x64 C++ Build Tools：原生排序扩展实际编译成功
- 上游：`Zleap-AI/SAG-Benchmark`
- 固定提交：`bb7f82751ba1576219f9d9ebd021128603d130c3`
- 上游 7 个文件均通过脚本内置 SHA-256 校验；另在空白隔离目录实际运行下载/安装函数，随后成功加载并执行 smoke。

## 已执行并通过

| 项目 | 实际结果 |
|---|---|
| 固定版本源码下载 | PASS；空白隔离目录下载并校验上游文件 |
| 安装入口 | PASS；`setup` 返回 `READY` |
| 官方引擎加载 | PASS；MSVC 原生扩展可加载 |
| 英文多跳 smoke | PASS；3 篇文档、3 个 chunks、2 次本地模拟 JEV 请求、2 轮扩展；第二跳找到 Bob/Acme 文件 |
| ai-tmp 文件索引 | PASS；原始仓库快照 6 个文件、52 个 chunks，数据库约 180 KB |
| 增量更新 | PASS；新增测试文件后变为 7 个文件、53 个 chunks，fingerprint 随之变化 |
| 中文多跳 | PASS；先检索“林青负责维护 ai-tmp”，再通过“林青”扩展到“林青是星河科技的工程师”，hop 0 / hop 1 分数分别为 0.99 / 0.98 |
| 敏感文件排除 | PASS；`.env`、`credentials.json`、`secret-demo.md`、`api_key_notes.md`、`token-demo.txt` 五个合成测试文件全部被跳过，未进入 source_files |
| 索引隐私属性 | PASS；索引构建不调用模型，SQLite 不保存源文正文副本 |
| CLI / Python 语法 | PASS；`--help` 和 `py_compile` 通过 |

所有 JEV smoke 请求均指向本机 loopback 测试服务，输出记录 `external_network_calls=0`。中文测试使用独立本地测试夹具，不是生产语料准确率评测。

## 尚未验证

1. **生产 JEV API**：没有配置 `%LOCALAPPDATA%\ai-tmp-sag2\.env`，没有发送真实请求。真实检索会把候选文本发送给配置的 JEV 服务，可能产生费用；应由使用者明确配置并确认服务商/费用后再测。
2. **跨 AI 客户端调用**：当前交付是本地 CLI + 本地 SQLite，不是已部署的公共 MCP 服务。其他 AI 必须能访问这台电脑上的 CLI，或由其本地 Agent 调用；仅有 GitHub 仓库链接不代表远端 AI 自动拥有本机索引。
3. **大语料效果**：当前真实 ai-tmp 顶层快照只有 6 个正式文件；需要更多真实交接文件做 Recall@K、MRR、误召回和延迟测试。
4. **生命周期自动清理**：现有 30 天规则仍是清理参考，SAG2 不会自动删除 GitHub 文件。

## 使用边界

- GitHub `ai-tmp` 仍是临时文件公开中转站；SAG2 只在本机索引本地克隆。
- SQLite 数据库和 JEV 配置放在 `%LOCALAPPDATA%\ai-tmp-sag2\`，不要提交到 GitHub。
- `index` 不调用模型；`search` 使用 JEV，候选片段会发给外部服务。
- 搜索结果必须回到原文件核对，SAG2 不替代项目事实源。
- 公开仓库禁止放入真实凭据、私人聊天、个人资料或未公开业务数据。

## 复测命令

在 ai-tmp 本地克隆根目录：

```powershell
python ai-tmp-sag2.py setup
python ai-tmp-sag2.py smoke
python ai-tmp-sag2.py index
python ai-tmp-sag2.py status
```

真实 JEV 检索需要先在本机缓存目录配置 `.env`，具体格式见 [SAG2-使用说明.md](SAG2-使用说明.md)。
