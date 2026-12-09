# 饥荒自动陪玩：灵光执行任务书
日期：2026-12-09
任务编号：DST-AUTOPILOT-LINGGUANG-EXEC-001
执行方：灵光（实际工程执行）；总指挥与验收：ChatGPT

## 一、唯一目标
把现有红魔 NX669J 手机《饥荒》自动陪玩工程推进到真实可验证的自主拾取与砍树闭环。不是重建项目，不是只写方案或跑模拟测试，必须在现有工程上继续做，以手机游戏内状态变化作为验收证据。

## 二、正式工程与数据
- 工程根目录：C:\Users\ide0007\Desktop\deliverable\android-game-autopilot-lab
- 项目 ID：android-game-autopilot-lab
- 项目记忆：C:\Users\ide0007\Desktop\deliverable\.infra\project-memory\project-461caa24ad26e94e
- 本轮真实采集 session：datasets/inbox/20261209T055714Z-673f1989/
- 采集账本：datasets/manifests/collection-ledger.jsonl
- 设备：红魔 NX669J，无线 ADB；本地模型服务 127.0.0.1:8019（Qwen3.8-2B Q4_K_M）
- 视频采集：现有 scrcpy-MJPEG，7183；禁止并行启动第二个 scrcpy 会话。
- 临时交接仓库：a2315758011/ai-tmp；正式成果只写正式工程，交接摘要可同步临时仓库。

## 三、接手先做
1. 读取 ai-tmp README 与最新 DST handoff；再读取正式项目 AGENT_PROTOCOL、PROJECT_REGISTRY、ENDPOINTS、CAPABILITIES、PROJECT_MEMORY、PROJECT_DECISIONS、PROJECT_STATE、STATUS、CHECKPOINT。
2. 恢复项目上下文、检查资源锁、当前 ADB 设备、8019 health、7183 视频流；不要重启 4173/4174，不要重置账号/历史，不要另起 scrcpy。
3. 核对当前源码和实时状态，不能照抄旧 checkpoint。Checkpoint 10 曾记 screen_mode=unknown，但 2026-12-09 最新只读 probe 已恢复 gameplay（confidence 0.825989，2400x1080）。
4. 已成功采集10帧：session 20261209T055714Z-673f1989，全部 gameplay；OCR 能读 health/hunger/sanity=160/160/175、沙盒任务2/5、家园任务3/3；enemy_near=null、inventory_complete=false、crockpot_visible=null。所有帧来自单一短 session 且相似，不能冒充独立训练/验证样本。
5. 当前回归测试：76/76 PASS。它们验证逻辑，不代表已实机拾取/砍树。

## 四、执行顺序
### A. 视觉证据审查
- 打开并检查上述10张真实 JPG，不得只看 OCR JSON。
- 计算图像差异/重复率，识别相机是否静止、游戏是否在变化；确认玩家、树木、掉落物、地图地面、敌对/中立生物、HUD、背包栏区域是否可见。
- 产出逐帧审查记录和可视化拼图，指出感知漏检根因。若画面长期静止或样本不包含目标，禁止用这些帧训练目标检测器。

### B. 扩充多样化数据集
- 复用 capture_readonly.py 与现有单一 scrcpy-MJPEG 通道；先只采集，不触控。
- 采集多个独立 session，覆盖不同地形/镜头、玩家、树木不同成长阶段、浆果/树枝/草/燧石、敌对生物、非敌对生物、未知生物、背包槽位、斧头装备/未装备、菜单遮挡和低质量画面。
- 每个 session 保留原图、时间戳、设备、分辨率、帧龄、SHA-256、screen_mode、session ID。
- gameplay-only 门禁保留；未知/教程/菜单帧单独分桶，不得混入 gameplay 标签。分批采集，先审查小批质量再扩大。

### C. 标注和检测器
- 检查是否已有标注工具/检测器训练 pipeline；优先复用，不重复造轮子。
- 类别至少包括 player、tree、pickup_item（berry/twig/grass/flint）、creature_hostile、creature_neutral、creature_unknown、inventory_slot、axe_equipped。
- 逐图复核标签；未知生物必须保留 unknown，不允许按外观猜成安全。
- 按 session 划分 train/validation/test，禁止相邻帧跨集合泄漏。
- 建立基线，再训练/适配专用检测器。记录模型架构、权重、配置、数据版本、随机种子、硬件和耗时。
- 独立 test 报告逐类 precision、recall、F1、混淆矩阵、mAP（适用时）和漏检案例。敌对生物漏检是安全关键问题，不能只报告总体准确率。
- 数据不足或检测质量不达标就继续采集/标注；不得虚构模型结果。

### D. 接入决策与控制
- 复用 autopilot/dont_starve_gathering.py、DontStarveVisualEvidenceAdapter、Local Brain、ActionQueue 和单写者控制器。
- 每帧最多一个动作；动作后重新观察；画面过期、玩家定位失败、目标低置信、敌情未知/有敌人、背包状态不完整、斧头装备未知时拒绝危险动作。
- 先 dry-run 验证目标框坐标与屏幕坐标映射，不得盲点。
- 达到感知门槛后先做单次低风险拾取测试：动作前后截图对照，验证物品消失/靠近且背包对应槽位数量增加；不成立即判失败并停止。
- 拾取闭环通过后，再做单次砍树：确认斧头已装备、周围敌情明确安全、树木目标置信度足够；验证树木状态变化、木材掉落并进入背包。
- 每次只执行一个动作并复查。禁止长时间盲操作、连续脚本乱点或伪造状态。

## 五、禁止事项
- 不要重建项目、另开并行工程或覆盖用户数据。
- 不要启动第二个 scrcpy 会话。
- 不要重启 Gateway/Primary（4173/4174），不清理账号/历史，不卸载软件。
- 未获明确授权不得删除原始数据或改动正式运行配置。
- 不得将 OCR 读到 HUD 等同于识别游戏世界目标；不得将76/76单元测试等同于实机成功。
- enemy_near 未知时不得授权拾取/砍树。
- 不要只交付提示词、规划文档或“已完成”文字；必须产出实际文件、模型/标注/测试结果和可复核证据。

## 六、交付要求
在正式工程内提交：
1. reports/visual-dataset-audit.md：10帧视觉审查、帧差、漏检根因。
2. 数据集版本目录、标注文件、类别规范和 session 划分清单。
3. 检测器训练脚本/配置/权重（若达到训练条件）与独立测试报告。
4. 控制闭环变更、单元/集成/实机测试报告、动作前后截图及账本记录。
5. 更新 STATUS.md、CHECKPOINT.md、PROJECT_STATE.json、PROJECT_MEMORY.md。
6. 将摘要和下一步同步到 a2315758011/ai-tmp，正式工程仍为事实源。
最终报告列明已执行、已验证、未验证、阻塞、实际路径、测试命令与结果、实机证据及剩余风险。不能声称未完成的能力已经完成。

## 七、完成标准
- 至少一次真实手机拾取闭环成功，背包数量有前后证据。
- 至少一次真实手机砍树闭环成功，树木变化与木材入包有前后证据。
- 动作单步、状态可追踪、敌情不明时拒绝执行。
- 独立测试集达到预先写明的逐类阈值，尤其敌对生物召回率达到安全门槛；未达标不允许实机危险动作。
- 原有测试和新增测试通过，实机证据可复核。

请立即接手执行，不要向用户索要已在工程和本任务书中提供的信息。遇到问题先查源码、日志、接口和现有工具，自己排障并继续推进；只有必须由用户亲自完成的设备操作才上报。