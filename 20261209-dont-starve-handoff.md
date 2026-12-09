# Don't Starve 手机自动陪玩 — 跨会话交接包

更新日期：2026-12-09  
项目：Android Game Autopilot Lab  
项目 ID：`android-game-autopilot-lab`  
项目相对路径：`deliverable/android-game-autopilot-lab`（准确绝对路径必须从工作站 PROJECT_REGISTRY 查询）  
当前正式检查点：Checkpoint 10  
任务目标：让红魔 NX669J 手机端《饥荒》自动陪玩真正学会安全拾取物品和砍树，并以游戏状态变化验收。

> 本文件是跨聊天导航摘要，不是项目事实源。接手 AI 必须先恢复正式项目上下文并重新核实实时状态。不要把本文件或旧聊天摘要当作最新运行证据。

## 1. 一句话说明现在在做什么

砍树/拾取的确定性技能规划器已经写好并通过模拟测试；当前真正缺的是饥荒专用视觉检测能力，以及从视觉识别到单次触控、再到结果验证的实机闭环。**目前不能宣称手机已经会砍树或捡东西。**

## 2. 当前已完成（项目文件记录）

- `autopilot/dont_starve_gathering.py`：已实现保守的拾取/砍树技能规划器。
- `GATHERING_SKILL.md`：记录技能规则与验收边界。
- 拾取优先；砍树必须明确确认已装备斧头。
- 每个新鲜画面最多一个动作；动作后必须重新观察，不允许盲目连续点击。
- 敌情未知、画面过期、玩家定位不唯一、目标置信度不足、坐标非法等情况一律 inspect，不执行动作。
- `DontStarveVisualEvidenceAdapter` 已透传检测框及显式斧头装备证据。
- 8 项技能规划器单测 + 1 项异步感知集成测试已加入。
- 项目最近记录的 Python 全量测试为 76/76 PASS；compileall、Schema 检查、采集脚本帮助/编译检查通过。接手时必须重新运行测试确认，不可直接沿用旧成绩。
- `datasets/capture_readonly.py` 已加入：复用单一 scrcpy-MJPEG 会话，只读采集、记录 SHA-256/来源/帧龄/屏幕模式，不发送触控；默认只接受识别为 gameplay 的画面。

## 3. 当前阻塞与最后已知设备状态

- 没有发现饥荒专用玩家/树木/掉落物/敌对生物检测权重；现有 ONNX 文件属于 RapidOCR，不是目标检测模型。
- 数据集当前为空；只有 Schema/采集框架，没有可用于训练和独立评测的标注集。
- 最近一次项目检查点的手机画面被教程弹窗遮挡；screen parser 返回 `unknown`，关闭按钮 OCR 置信度为 0.661。此前因此没有自动点击，也没有发送手机触控。
- 最近一次检查点记录 NX669J 无线 ADB 在线、本地 Qwen 服务 `127.0.0.1:8019` 健康；这些是历史检查结果，**本次接手必须重新检查**。
- 不得启动第二个并行 scrcpy 会话；优先复用项目既有 MJPEG 通道。
- 不得将敌情未知解释为“没有敌人”；不得将快捷栏解释为完整背包；不得将模型建议当成视觉证据。
- 尚未完成真实拾取、真实砍树、库存数量变化验证或树木状态变化验证。

## 4. 接手时必须先做的恢复动作

1. 读取工作站 `.infra/AGENT_PROTOCOL.md` 和 `.infra/PROJECT_REGISTRY.json`，确认项目身份、路径与当前授权。
2. 使用精确项目 ID `android-game-autopilot-lab` 恢复项目上下文；读取：
   - `.infra/project-memory/project-461caa24ad26e94e/PROJECT_MEMORY.md`
   - `.infra/project-memory/project-461caa24ad26e/PROJECT_DECISIONS.md`
   - `.infra/project-memory/project-461caa24ad26e/PROJECT_STATE.json`
   - 项目内 `STATUS.md`、`CHECKPOINT.md`、`GATHERING_SKILL.md`、`datasets/README.md`
3. 检查项目锁，确认没有其他 Agent 正在写入。
4. 重新检查 ADB、模型服务、当前手机画面、scrcpy/MJPEG 进程与端口。只做只读检查，不要为诊断擅自发触控。
5. 重新运行 Python 全量测试、compileall、Schema 校验；记录本轮真实结果。
6. 依据最新画面判断能否安全采集。若仍为教程弹窗或 screen mode unknown，不要通过低置信度 OCR 猜测关闭按钮；先取得可靠界面证据/用户处理后的新画面。

## 5. 下一步执行顺序

**优先目标：先建立真实视觉数据，再实机拾取，再实机砍树。**

1. 获得干净的游戏内画面后，运行：
   `python datasets/capture_readonly.py --count 10 --interval 1`
2. 采集多个独立 session，覆盖玩家、树木、掉落物、敌对/中立/未知生物、斧头装备状态、背包槽位。
3. 人工复核标注；按 session 划分 train/validation/test，禁止相邻帧泄漏到不同集合。
4. 复用兼容的成熟检测模型/训练工具，或训练专用检测器；用 held-out 测试集报告逐类 precision/recall、混淆矩阵、mAP 和敌对/中立混淆。
5. 只有检测器和安全证据达到门槛后，才将 planner 接入单写者 ActionQueue。
6. 实机拾取：只执行一次，重新观察并确认背包对应物品数量增加。
7. 实机砍树：明确确认斧头装备，只执行一次，重新观察并确认树木状态变化/木材掉落或数量增加。
8. 两项分别多轮回归；失败、误识别或无效动作进入错误样本库。不得用模拟测试替代实机验收。

## 6. 安全与工程边界

- 低血量、敌情未知、画面过期、玩家/目标定位不确定：不采集、不砍树、不移动，先 inspect 或 retreat。
- 每帧最多一个动作，动作后等待新帧并验证状态差异。
- 不修改无关 AI 管家、手机控制生产配置或其他项目。
- 不重置手机、不重新配对无线 ADB，除非确认设备实际离线且有必要。
- 不启动重复 scrcpy，不让多个 Agent 同时写同一项目。
- 训练数据、截图和模型文件上传公开仓库前必须确认可公开；本交接包不包含手机序列号、凭据、原始截图或私人数据。

## 7. 最终验收定义

只有同时满足以下条件，才能说“学会砍树和捡东西”：

- 拾取：视觉识别目标正确，单次动作执行后背包数量确实增加。
- 砍树：确认斧头装备、目标树木正确，单次动作后树木状态确实改变并获得木材。
- 安全：敌人/未知目标、过期画面和低置信度场景能正确拒绝动作。
- 稳定性：多轮实机测试无误点、无重复盲点，日志能追溯每次观察、决策、动作和结果。

模拟单测通过、技能文件存在、模型给出 gather/chop 建议，都不等于实机验收通过。

## 8. 关键文件索引

- `autopilot/dont_starve_gathering.py`
- `autopilot/dont_starve.py`
- `autopilot/runtime.py`
- `autopilot/action_queue.py`
- `datasets/capture_readonly.py`
- `datasets/README.md`
- `datasets/schema/dont-starve-frame.schema.json`
- `tests/test_dont_starve_gathering.py`
- `tests/test_gathering_perception_integration.py`
- `GATHERING_SKILL.md`
- `STATUS.md`
- `CHECKPOINT.md`

## 9. 新会话启动提示

请接续项目 `android-game-autopilot-lab`，目标是完成《饥荒》实机安全拾取与砍树。先读取本交接包，再从工作站 PROJECT_REGISTRY 恢复精确项目上下文，检查锁和真实运行状态，复核源码与测试。不要重做已经完成的技能规划器，不要把 76/76 旧测试结果当作本轮结果。当前首要阻塞是缺少饥荒专用检测器/标注数据；按“干净画面采集 → 标注 → held-out 检测评测 → 单写者动作闭环 → 拾取验证 → 砍树验证”推进。任何真实状态未知时保持 inspect，不要盲目触控。


## 10. 2026-12-09 新会话恢复后的最新复核
- 已从 ai-tmp 优先读取本交接包，再恢复工作站精确项目 ID `android-game-autopilot-lab`；工作站资源锁列表为空。
- 本轮重新执行全量测试：76/76 PASS（1.413s）；`python -m compileall -q autopilot tests` PASS；JSON Schema Draft 2020-12 `check_schema` PASS。
- 无线 ADB 当前恰好发现一台 NX669J 在线设备；本地 Qwen 服务端口 `127.0.0.1:8019` 可连接。
- 只读运行 `python probe_gameplay_screen.py`，复用项目既有单一 scrcpy-MJPEG 会话：2400x1080、video_available=true，但 screen_mode=unknown、screen_confidence=0.0；`input_sent=false`。探测脚本已在 finally 中关闭会话。
- 复核结束后无 scrcpy 进程、7183 无监听；未发送任何触控。
- 当前数据采集仍被 screen_mode=unknown 门禁阻止。不能把未知画面强行作为游戏训练数据，也不能盲点关闭按钮。下一步需先取得可确认的 gameplay 画面，再执行只读采集；如果用户已在手机上处理过弹窗，应重新跑只读探测确认，而不是假设状态已改变。

- 本轮随后通过 `GET http://127.0.0.1:8019/health` 重新确认本地模型服务 HTTP 200，返回 `status=ok`。
- 正式项目 `STATUS.md`、`CHECKPOINT.md`、`PROJECT_STATE.json`、`PROJECT_MEMORY.md` 已同步本轮结果；当前恢复点为 Checkpoint 10。
