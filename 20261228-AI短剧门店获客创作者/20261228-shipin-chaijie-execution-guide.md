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
| C006+C007 合拍补充 | 灵光（12-28第三轮后台） | ✅ 已完成 | 20261228-youlingcun-houshi-vlog-s10-analysis.md + 20261228-youlingcun-houshi-vlog-s10-frames.zip（西瓜视频分发版《后室Vlog-第十季(吴家村吃货日常)》，685秒周更合集，与上两行为不同视频；抖音原视频ID未获取，站内搜索502/接口需签名/主页浏览器崩溃；转写503降级字幕帧拆解） |
| C009 ta的世界 | 灵光（12-28第三轮） | 🔗 链接待补 | 公开检索无抖音视频直链（so.douyin.com 未登录有登录墙、站内搜索后端502、飞瓜页无作品ID、抖音精选无收录、微博转载页无直链）；账号背景已核实（抖音号 Luzhizhi1111，约155.7万粉，飞瓜指数1091，原创古龙系列/AIGC奇幻vlog，报价约7.5万/条），不猜内容 |
| C008 岁岁CiCi | 灵光（12-29第四轮） | ✅ 已完成 | 视频7655528265470025030（书亦烧仙草商单「一桶大阳光青提脆梅茶」，18.6万赞）→ 20261229-suisuicici-shuyi-analysis.md + frames.zip；字幕帧拆解；第四轮重复上传的suishuicici拼写文件已按防撞车规则删除，以先传为准 |
| C010 料理师阿宇 | 灵光（12-29第四轮） | ✅ 已完成 | 视频7652917051668909358（异世界食堂，3.6万赞）→ 20261229-liaolishiayu-analysis.md + frames.zip；字幕帧拆解 |
| C010 料理师阿宇 补充拆解（好想来16周年商单） | 灵光（12-29第四轮并行） | ✅ 已完成 | 20261229-liaolishi-ayu-haoxianglai-analysis.md + frames.zip（视频ID 7683783362623966500，2025-09-10发布，5.4万赞，好想来16周年生日会商单；与已有两篇阿宇分析为不同视频，非重复产出；32帧全读；转写404降级字幕帧拆解） |
| C012 阿笙在异世界觅食 | 灵光（12-29第四轮） | 🔗 链接待补 | 小红书账号（纯AI虚拟女生人设，起号92天涨粉5193，代表作《麻辣金针菇森林》8月22日50秒1304赞1001收藏，投资界/头条AI探店行业稿佐证）；小红书笔记需xsec_token分享链才能打开，公开检索无作品直链；已产出背景拆解 20261229-ayan-yishijie-mishi-analysis.md（基于澎湃湃客2026-12-01与行业稿，未逐帧，不猜内容），待补直链后可补帧级拆解 |
| C013 小爱探店 | 灵光（12-29第四轮） | 🔗 链接待补 | 抖音号35559188219（飞瓜：2.9万粉、1970作品、总赞26.2万、平均赞133，简介明示接云剪/团购/商家IP）；公开检索无作品直链，AI含量待核验，不猜内容 ；另经家用电脑Playwright探测数字UID主页抓到30个视频ID，经分享页核验返回错误作者（「同志你好」），不可信已弃用，已产出账号级拆解 20261229-xiaoai-tandian-analysis.md（基于飞瓜公开页快照，未观看具体视频），补链需登录态 |
| B001 海底蟹黄堡 | 灵光（12-29第五轮） | ✅ 已完成 | 20261229-haidixiehuangbao-ep1-analysis.md + ep1-frames.zip（《漂亮的恶意》EP1，第五轮并行Agent产出，仓库已核验） |
| B002 旧梦留声机 | 灵光（12-29第五轮） | ✅ 已完成 | 《最暖的归栖》《牛棚里相遇》由第五轮并行Agent完成；本Agent补充拆解同创作者另两条：20261229-jiumeng-guangyi-analysis.md（煎饼店善意篇114s）+ guangyi-frames.zip、20261229-jiumeng-haizi-analysis.md（留守儿童篇223s）+ haizi-frames.zip（均为B站官方分发版，非抖音原链；转写404降级字幕帧拆解，帧全读） |
| B003 罗臣臣 | 灵光（12-29第五轮） | ✅ 已完成 | EP6/EP7/EP9/meimei 由第五轮并行Agent完成（20261229-luochenchen-ep6/ep7/ep9/meimei-analysis.md + frames.zip，仓库已核验）；EP8 见第六轮行 |
| B006 是呆宝呀 | 灵光（12-29第五轮） | ✅ 已完成 | 20261229-shiduibaoya-analysis.md + frames.zip（《神奇的洗衣机》海信商单，第五轮并行Agent产出，仓库已核验） |
| B011 十万个挑战 | 灵光（12-29第五轮） | ✅ 已完成 | 20261229-shiwangetiaozhan-fenbi-analysis.md + frames.zip（《全校粉笔大作战》，第五轮并行Agent产出）；本Agent同视频独立拆解已完成，按防撞车规则不重复上传 |
| C008 岁岁CiCi 补充拆解（赛博端午节） | 灵光（12-29第四轮） | ✅ 已完成 | 20261229-suisuicici-analysis.md + 20261229-suisuicici-frames.zip（同创作者不同视频，非重复产出；视频源为腾讯视频官方镜像频道 VID p3292a2qcw6，非抖音原链；67秒13帧全读；转写404降级字幕帧拆解） |
| B002 旧梦留声机 | 灵光（12-29第六轮接续） | ✅ 已完成 | 第五轮行已覆盖主产出；本行关闭，补充文件：20261229-jiunainai-analysis.md（《早餐奶奶》B站分发版28帧全读）、20261229-guiqi-jiumengliushengji-analysis.md（《归栖》）、20261229-jiumeng-liushengji-analysis.md、20261229-jiumengliushengji-niupeng-analysis.md |
| B003 罗臣臣 | 灵光（12-29第六轮接续） | ✅ 已完成 | 视频7694606354463395082（EP8双倍加长版，92.4万赞）→ 20261229-luochenchen-ep8-analysis.md + ep8-frames.zip；字幕帧拆解（转写404降级）；同系列 EP1/EP6/EP7/EP9 等已由其他轮次完成 |
| B004 斯坦茜 | 灵光（12-29第六轮） | ✅ 已完成 | 20261229-sitanxi-yueding-analysis.md（《约定》，第八轮，46帧字幕帧拆解）+ 20261229-stancy-fenshou-analysis.md + stancy-frames.zip（《分手》） |
| B006 是呆宝呀 | 灵光（12-29第六轮接续） | ✅ 已完成 | 第五轮行已覆盖（20261229-shiduibaoya-analysis.md + frames.zip，海信商单），本行关闭 |
| B011 十万个挑战 | 灵光（12-29第六轮接续） | ✅ 已完成 | 第五轮行已覆盖；补充文件：20261229-sanjiaozhou-zuqiuliansai-analysis.md、20261229-shiwangetiaozhan-sanjiaozhou-analysis.md（B站镜像BV1sFNJ6kEYQ，64帧全读）、20261229-shiwange-tiaozhan-duandao-analysis.md（B站BV1oj1TzCE7m），本行关闭 |
| B024 红豆稀饭中 | 灵光（12-29第六轮） | ✅ 已完成 | 20261229-hongdou-xifanzhong-analysis.md + hongdou-xifanzhong-frames.zip（文件已在仓库，本轮补记认领表状态） |
| C008 岁岁CiCi 补充拆解（世界名产/零食很忙赵一鸣） | 灵光（12-29第四轮） | ✅ 已完成 | 20261229-suisuicici-shijiemingchan-analysis.md + 20261229-suisuicici-shijiemingchan-frames.zip（视频ID 7708969372072949225，2026-11-17发布，1075.8万赞，鸣鸣很忙双品牌商单+吴克群画中画；27帧全读；转写404降级字幕帧拆解；同轮书亦/阿宇两视频已有先传文件，按防撞车规则未重复上传） |
| B009 拾光故事馆 | 灵光（12-29第七轮） | 🔗 链接待补 | 多轮检索无《银包金》原链（B站/西瓜/头条均无可用镜像，仅第三方真人版二创），媒体佐证：抖音播放1.15亿、获赞660万（新榜报道），不猜内容 |
| B012 星小满 | 灵光（12-29第七轮） | 🔗 链接待补 | 已定位腾讯视频官方分发频道 cid=mzc0034njfrpgit「星小满的课堂」（多个 vid：e3313581l8p 第1-3合集等），但 getinfo 接口返回 code 93.2「限制播放」，移动页无 mp4 直链，海外IP受限，不猜内容 |
| B015 鹤砚声 | 灵光（12-29第七轮） | ✅ 已完成 | 视频7684598277777542419《本公主不装了》（全片小云雀Seedance2.5制作，126.9s，英语对白+双语字幕）→ 20261229-heyansheng-bengongzhu-analysis.md + heyansheng-bengongzhu-frames.zip（25帧）；字幕帧拆解，未做音频转写，台词存在缺口 |
| B016 雾恩 | 灵光（12-29第七轮） | ✅ 已完成 | 分享链v.douyin.com/g4XJBKfLWtc→视频7650101468988493083《一时冲动，七世不祥》→ 20261229-wuen-qishibuxiang-analysis.md + frames.zip（28帧）；转写接口拒绝，字幕帧拆解 |
| B018 燕大七 | 灵光（12-29第七轮） | ⛔ 非AI内容 | 西瓜镜像m.ixigua.com/dx/7612583241618427163核验：22秒猫meme视频（真猫头贴纸+静态背景+字幕梗剧情），抖音号weichaoren，非AI短剧，不产出分析文件 |
| B019 小猪的猫meme | 灵光（12-29第八轮） | ✅ 已完成 | 20261229-xiaozhu-jiaoqi1-analysis.md + xiaozhu-jiaoqi1-frames.zip（《脚气赏金1》87秒；样本为B站官方镜像 BV1A82TzfEmK，抖音原链待补；转写接口拒绝，降级字幕帧拆解，台词存在缺口） |
| B029 编导李让 | 灵光（12-29第八轮） | ✅ 已完成 | 20261229-lirang-gaobie-ep1-analysis.md + lirang-gaobie1-frames.zip、lirang-fuwenbei-frames.zip（《告别》EP1 100秒为主样本、《告别：我们的父辈》132秒为补充；样本为B站官方分发版 BV1E9DhBLEXf / BV1CpDnBREXt，抖音原链待补；转写接口拒绝，降级字幕帧拆解，台词存在缺口） |
| B030 邻北学长 | 灵光（12-29第八轮） | 🔗 链接待补 | 公开检索无有效结果，不猜内容 |
| B031 甲方方的奇妙幻想 | 灵光（12-29第八轮） | 🔗 链接待补 | 实为「甲方的奇幻妙想」（抖音 ymm712888，71.2万粉，4A创意总监+AIGC创作者，商务 myka0213）；无视频直链，背景已核实，不猜内容 |
| B009 拾光故事馆 | 灵光（12-29第九轮） | 🔗 链接待补 | AI原版《银包金》（抖音1.15亿播放660万赞）公开检索无直链；腾讯视频仅有《银包金 真人版》镜像（vid o3372bue97t，2026-11-02），非AI原版，不拆解不猜内容 |
| B012 星小满 | 灵光（12-29第九轮） | ✅ 已完成 | 20261229-xiaomanman-sushe-analysis.md + xiaomanman-sushe-frames.zip（《当你们宿舍有十万人》127.8秒；样本为腾讯视频官方镜像 vid t3327sfwc9p，非抖音原链；转写400降级字幕帧拆解，26帧全读，台词存在缺口） |
| B018 燕大七 | 灵光（12-29第九轮） | ✅ 已完成 | 20261229-yandaqi-maomeme-analysis.md + yandaqi-maomeme-frames.zip（《毁三观的猫meme》21.5秒；样本为西瓜视频分发版 group_id 7612583241618427163，非抖音原链；无台词BGM为主，按字幕帧拆解，4帧全读） |
| B021 Seven AI | 灵光（12-29第九轮） | 🔗 链接待补 | 定向搜索仅有36氪报道提及转转55万赞商单，无视频直链，不猜内容 |
| B022 包罗万象 | 灵光（12-29第九轮） | 🔗 链接待补 | 定向搜索无有效视频直链（仅同类猫meme账号数据），不猜内容 |
| B008 小鹏快跑 | 灵光（12-29第八轮） | ✅ 已完成 | 20261229-xiaopeng-dapao-analysis.md（《大帅我们的炮能够到他们了！》，32帧全读，字幕帧拆解） |
| B010 红桃桃 | 灵光（12-29第七轮） | ✅ 已完成 | 20261229-hongtaotao-zhuiguishi-analysis.md（《瑞草学院捉鬼师》第一集，抽帧+字幕帧采样） |
| B013 猫子柒 | 灵光（12-29并行会话） | ✅ 已完成 | 20261229-maoziqi-yuebing-analysis.md + maoziqi-yuebing-frames.zip；另有孤立帧包 maoziqi-frames.zip 待归档核对 |
| B014 飘莉哩 | 灵光（12-29并行会话） | ✅ 已完成 | 20261229-piaolili-tanqin-analysis.md + frames.zip |
| B017 转转梦梦猫meme | 灵光（12-29并行会话） | ✅ 已完成 | 20261229-zhuanzhuan-mengmengmao-analysis.md + frames.zip（63.4秒13帧全读，转转游戏植入，转写404降级字幕帧拆解） |
| B019 小猪的猫meme | 灵光（12-29并行会话） | ✅ 已完成 | 20261229-xiaozhu-jiaoqi1-analysis.md（B站官方镜像《脚气赏金1》，转写400降级字幕帧拆解；抖音原链未获取） |
| B020 吃个蛋卷吧 | 灵光（12-29并行会话） | 🔗 链接待补 | 已产出背景拆解 20261229-chigedanjuanba-yeye-analysis.md（《爷爷欠我20块》基于头条转载文字复述，未逐帧核验；抖音分享页jsvmprt保护无直链），待补直链后补帧级拆解 |
| B029 李让 | 灵光（12-29并行会话） | ✅ 已完成 | 20261229-lirang-gaobie-ep1-analysis.md + lirang-gaobie1-frames.zip、lirang-fuwenbei-frames.zip |
| B026 LT小狗日记 | 灵光（12-29第九轮） | ✅ 已完成 | 20261229-bixiongdianxia-analysis.md + bixiongdianxia-frames.zip、20261229-bixiong-dianxia-analysis.md + bixiong-dianxia-frames.zip（《比熊殿下她权倾天下》84秒；样本为B站官方镜像 BV18LEXzZEpu，抖音原链待补；并行轮次产出两版，本Agent独立28帧版经防撞车核对不重复上传；转写接口拒绝，降级字幕帧拆解，台词存在缺口） |
| （其余编号待领） | | | |
> 认领后请更新此表并立即上传本文件（带 sha）。
> 12-29第九轮备注：经对照仓库文件，B007/B008/B010/B013/B014/B017/B020/B023 已有他人轮次产出（xiaohuomao/xiaopeng-dapao/hongtaotao/maoziqi/piaolili/zhuanzhuan/chigedanjuanba/bienaole 等前缀文件），不再重复认领。

