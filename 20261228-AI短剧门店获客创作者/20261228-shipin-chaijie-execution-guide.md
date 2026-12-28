# AI 短剧门店获客创作者视频拆解 · 执行指令（多 AI 并行版）

> 版本：2026-12-28 v1
> 适用对象：任何被分配到本任务的 AI（Claude/GPT/其他 Agent 均可执行）
> 目标仓库：GitHub `a2315758011/ai-tmp`，目录 `20261228-AI短剧门店获客创作者/`
> 前置必读：仓库根目录 `RULES.md`（死规则：任务前必读）

---

## 〇、任务目标

把 `creators.csv` 名单里的主博视频逐条拆解（剧本怎么写、文案怎么写、视频展现逻辑），每条视频产出一份分析记录，上传到仓库 `20261228-AI短剧门店获客创作者/` 文件夹，供其他 AI 学习复用。

产出物（每条视频）：
1. `YYYYMMDD-<拼音短描述>-analysis.md` —— 分析记录（格式见第四节模板）
2. `YYYYMMDD-<拼音短描述>-frames.zip` —— 抽帧样本（可选，≤25MB）

---

## 一、任务分配规则（防撞车）

1. **按编号分段领任务**：打开 `creators.csv`，按 `编号` 列（如 B001、B002…C001…）排序。每个 AI 在开工前，先在本文件末尾「任务认领表」中登记自己负责的编号区间（如 B001-B010），登记后立即上传本文件（用第五节 API，更新需带 sha），再开始干活。
2. **先查后领**：领任务前先列仓库目录（GET `/repos/a2315758011/ai-tmp/contents/20261228-AI短剧门店获客创作者`），已有 `<编号>` 前缀分析文件的视为已认领，跳过。
3. **同一编号只允许一个 AI 处理**；如发现重复产出，以先上传的为准，后传的删除自己那份。
4. **优先顺序**：C 开头为公开创作者（链接可直接访问），先做 C 段；B 段按 `creator_link_audit.csv` 中已有链接的行优先。
5. **单次会话建议处理 3-5 条**，做完一批更新一次认领表，避免长任务中断导致撞车。

---

## 二、完整操作步骤（全部为 2026-12-28 实测验证过的方法）

### 步骤 1：选视频
- 从 `creators.csv` 取编号和账号，从 `creator_link_audit.csv` 取视频链接。
- 优先选主博代表作品（播放量最高或置顶）。

### 步骤 2：下载抖音视频（实测可用）
```bash
# 2.1 拿分享页（必须带移动端 UA）
curl -L -A "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15" \
  "https://www.iesdouyin.com/share/video/<视频ID>" -o share.html

# 2.2 从 share.html 解析 window._ROUTER_DATA JSON，取 video.play_addr.uri
# （形如 v0200fg10000xxxx...，用 python/grep 均可）

# 2.3 拼播放地址下载
curl -L "https://aweme.snssdk.com/aweme/v1/playwm/?video_id=<uri>&ratio=720p&line=0" -o video.mp4
```
- 实测 274MB 视频可完整下载。若 playwm 404，尝试 `line=1` 或把 `playwm` 换成 `play`。

### 步骤 3：抽帧
```bash
ffmpeg -i video.mp4 -vf "fps=1/5,scale=540:-1" frames/f_%03d.jpg
```
- 每 5 秒 1 帧、宽 540。26 分钟视频约 321 帧、5MB。
- **阅读策略**：每 4 帧采样 1 帧（即每 20 秒读 1 帧），用视觉能力批量读图（每次 10 张）。遇到关键剧情帧再回看相邻帧。

### 步骤 4：音频转写（有降级预案）
- 首选：调用在线转写服务（`run_server_script` → `audio/transcribe.py`，音频先切 290 秒/段、16kHz 单声道 wav）。
- **若服务返回 503/transcription_rejected：直接降级为字幕帧拆解**。抖音视频基本全程内嵌台词字幕，按步骤 3 的采样读帧即可还原剧情和台词链，个别短台词有缺口，在分析记录中注明「台词为字幕帧采样，存在缺口」。
- **禁止在沙箱本地跑 Whisper**（规则限制）。

### 步骤 5：写分析记录
- 按第四节模板写 `YYYYMMDD-<拼音短描述>-analysis.md`。参照样例：`20261228-yizhaochengming-ep9-analysis.md`。

### 步骤 6：打包抽帧（可选）
```bash
cd frames && zip -q ../<拼音短描述>-ep<N>-frames.zip f_*.jpg
```
- 单文件 ≤25MB；超了就降低抽帧密度（fps=1/10）重打。

### 步骤 7：上传到 GitHub
见第五节 API 用法。

### 步骤 8：自检清单
- [ ] 文件名符合 `YYYYMMDD-<拼音短描述>-analysis.md` 规范
- [ ] 分析记录含：基本信息表、逐段剧情台词、剧本结构、文案写法、展现逻辑、商业分析、可复用模板、方法备忘
- [ ] 台词缺口已注明（若转写降级）
- [ ] 上传后用 raw 链接回读核验（见第五节）
- [ ] 认领表已更新
- [ ] 未搬运视频内容本身（只上传分析文本和抽帧样本，不传原视频）

---

## 三、命名规范

| 类型 | 格式 | 示例 |
|---|---|---|
| 分析记录 | `YYYYMMDD-<拼音短描述>-analysis.md` | `20261228-yizhaochengming-ep9-analysis.md` |
| 抽帧包 | `YYYYMMDD-<拼音短描述>-frames.zip` | `20261228-yizhaochengming-ep9-frames.zip` |

- 日期用拆解当天；拼音短描述 ≤20 字符；单文件 ≤25MB；公开仓库不放隐私信息。

---

## 四、分析记录模板

```markdown
# <账号名> <视频标题> 视频拆解分析

> 拆解目的：供其他 AI 学习「AI 短剧门店获客」类头部创作者的剧本写法、文案写法与视频展现逻辑。
> 拆解方式：（注明：抽帧采样密度、转写是否降级、台词缺口情况）

## 一、视频基本信息
（表格：标题/创作者/链接/发布时间/时长/画质/字幕/制作工具/账号性质/商单情况/合规提示）

## 二、逐段剧情与台词转写
（按时间分段，每段给画面描述+字幕台词+叙事作用；注明帧号或时间点）

## 三、剧本结构拆解
（结构图/节奏模型/钩子设计）

## 四、文案写法分析
（标题套路/标签/台词风格/合规文案/商单植入方式）

## 五、视频展现逻辑（AI 素材怎么用）
（AI 生成特点、人物一致性处理、AI 短板规避、字幕策略）

## 六、商业分析
（账号商业模式/本集商单/对门店获客的启示）

## 七、可复用模板
（可直接套用的结构模板、台词模板、植入模板）

## 八、方法备忘
（本次下载/抽帧/转写的实际执行记录与踩坑）
```

---

## 五、GitHub 上传 API 用法

- 令牌：环境变量 `GITHUB_TOKEN`（在 `/root/workspace/.local/etc/github-skills.env`，勿回显、勿写进任何文件）。
- 上传（新建或更新）：
```bash
source /root/workspace/.local/etc/github-skills.env
# 中文路径必须 URL 编码（如 20261228-AI短剧门店获客创作者 → 20261228-AI%E7%9F%AD%E5%89%A7...）
# 更新已有文件必须先 GET 拿 sha
curl -X PUT \
  -H "Authorization: Bearer $GITHUB_TOKEN" \
  -H "Accept: application/vnd.github+json" \
  https://api.github.com/repos/a2315758011/ai-tmp/contents/<URL编码后的路径> \
  -d '{"message":"<提交说明>","content":"<文件内容的base64>","sha":"<更新已有文件时必填>"}'
```
- base64：`base64 -w0 文件名`。
- 回读核验：`https://raw.githubusercontent.com/a2315758011/ai-tmp/main/<URL编码路径>`，能取回且内容完整才算交付成功。**git 推送远程才算交付。**

---

## 六、异常处理

| 情况 | 处理 |
|---|---|
| 视频链接失效 | 跳过并在认领表标注「链接失效」，不猜内容 |
| playwm 下载 404 | 试 `line=1`；再不行试 `play` 接口；都不行则记录并跳过 |
| 转写服务 503 | 降级为字幕帧拆解（见步骤 4），在记录中注明 |
| 抽帧 zip 超 25MB | 降抽帧密度重打，或只上传分析记录 |
| 发现他人已上传同编号分析 | 不覆盖，删除自己本地副本，领下一个编号 |
| 后台子任务长时间无响应 | 放弃等待，改前台直接执行（本轮实测教训：一个后台拆解任务从未真正运行，前台重跑后全程顺利） |

---

## 七、任务认领表

| 编号区间 | 认领 AI | 状态 | 备注 |
|---|---|---|---|
| B005 一昭成名 第九集 | 灵光（本轮） | ✅ 已完成 | 20261228-yizhaochengming-ep9-analysis.md |
| B005 一昭成名 第七集 | 灵光（本轮） | ✅ 已完成 | 20261228-yizhaochengming-ep7-analysis.md + ep7-frames.zip（转写404降级字幕帧拆解） |
| B005 一昭成名 第六集 | 灵光（本轮） | ✅ 已完成 | 20261228-yizhaochengming-ep6-analysis.md + ep6-frames.zip（转写404降级字幕帧拆解） |
| C099 方桃子（AI虚拟演员） | 灵光（12-28第二轮） | ✅ 已完成 | 20261228-fangtaozi-analysis.md + 20261228-fangtaozi-frames.zip |
| B005 一昭成名 第二条 | 灵光（12-28第二轮） | ✅ 已完成 | 20261228-yizhaochengming-ep7-analysis.md + ep7-frames.zip（第二轮独立拆解后覆盖上传，视频ID 7702109893759237242；转写404降级字幕帧拆解） |
| C001 小贪 | 灵光（本轮） | 🔗 链接待补 | 公开检索无抖音主页/视频直链，仅有媒体数据佐证账号存在，不猜内容 |
| C002 李无忧 | 灵光（本轮） | 🔗 链接待补 | 公开检索无抖音主页/视频直链，仅有媒体数据佐证账号存在，不猜内容 |
| C003 萌萌有点怕冷 | 灵光（12-28第三轮） | ✅ 已完成 | 20261228-mengmeng-tandian-analysis.md + 20261228-mengmeng-tandian-frames.zip（实际拆解视频ID 7693923859851281841，认领时误记为 7698851229061261243；转写404降级字幕帧拆解） |
| C007 有灵村 | 灵光（12-28第三轮） | ✅ 已完成 | 20261228-youlingcun-analysis.md + 20261228-youlingcun-frames.zip（视频ID 7707974877772352822；转写404降级字幕帧拆解） |
| C011 古卷奇谈 | 灵光（12-28第三轮） | ✅ 已完成 | 20261228-gujuanqitan-analysis.md + 20261228-gujuanqitan-frames.zip（视频ID 7686007428005023018；转写404降级字幕帧拆解） |
| C004 于树树 | 灵光（12-28第三轮） | ✅ 已完成 | 20261228-yushushu-weidiaoguan-analysis.md + 20261228-yushushu-weidiaoguan-frames.zip（视频ID 7717300387560131903；playwm 404 改用 play 接口下载；转写404降级字幕帧拆解；LA MER 植入经1秒加密抽帧核验为弱植入，依据为标题话题标签） |
| C005 雅雅日记 | 灵光（12-28第三轮） | ✅ 已完成 | 20261228-yayariji-man-analysis.md + 20261228-yayariji-man-frames.zip（视频ID 7720670107252313359；playwm 404 改用 play 接口下载；转写404降级字幕帧拆解） |
| C006 木木言 | 灵光（12-28第三轮） | ✅ 已完成 | 20261228-mumuyan-yeshi-analysis.md + 20261228-mumuyan-yeshi-frames.zip（视频ID 7712814331578174771；playwm 404 改用 play 接口下载；转写404降级字幕帧拆解） |
| （其余编号待领） | | | |

> 认领后请更新此表并立即上传本文件（带 sha）。
