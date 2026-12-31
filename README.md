# hw-ai-hyw

基于 **OpenStreetMap + ESRI World Imagery 卫星图 + 官网实拍/教室照片 + 官方抖音实景 + 校区实测标注反馈** 的 **江西省赣州市厚德外国语学校（兴国路校区，兴国路 8 号）** 1:1 建筑级三维重构仓库（**Blender 5.2**）。

> **校区甄别说明**：本项目目标为**本部（兴国路校区）**（紧邻赣州市体育中心、兴国路高架南侧）。全量结合 `houdeschool.cn` 官网外景/教室实拍、学校官方抖音账号（`gzhdwgy`）10 条实景视频、ESRI z18 卫星图、高德卫星图实测标注与 OpenStreetMap `Way 973982278` 交叉核验，严格排除香江路校区 / 经开区校区素材。

## 一、融合版最新成果（完整保留上游 `ad61da6` + 本轮实测内部升级）

### A. 完整保留仓库主人最新升级（`ad61da6`）
- **`upgrade_photo_match_cinematic_v2.py`（`05E_PhotoMatch_Cinematic_V2`）**：程序化 PBR 做旧雨痕与微观凹凸、16 棵多枝亚热带香樟（已按排球场边界微调 3 棵避免遮挡/穿模）、户外羽毛球白线（平移避开排球场）、墙面排水管/空调外机阵列、暖色 3000K 校园路灯、赣州黄昏天际线（含 **`财富广场`** 双子塔）与平衡曝光后的黄昏日落天空着色器。
- **`upgrade_east3_entrance_photo_match.py`（`05F_East3_WestEntrance_PhotoMatch`）**：东三号楼西侧主入口精修（青绿竖筋雨篷、12 片嫩绿竖向百叶、暖黄吊顶、竖条采光窗、立柱灯与花箱绿植）。

### B. 本轮实测内部功能与生活配套升级
1. **严格回归 OSM 13 顶点真实校界（0 越界）与 6 处校门升级**：
   - **南门（兴国路 8 号）**：主碑+3D 徽标、**`兴国路 8`** 门牌、伸缩门、4 颗石墩、孔子像基座，及抖音实拍 **3 通道蓝色人行闸机与黄黑移动护栏**。
   - **东门（会昌路侧）**：独立门卫室、平挑檐雨篷、**`厚德外国语学校·东门`** 立体金字、伸缩门、独立红白道闸基座与闸杆、3 通道蓝色闸机与 4 颗石墩。
   - **西 1 门 / 西 2 门 / 西门 / 东北门**：均配保安岗亭、石墩、双开铁艺门或伸缩门、门牌与硬质出入口衔接路面（不设金洲城侧门）。
2. **全校连廊与走廊真互通（`kind="open"` 真穿通门洞）**：
   - **东 1 ↔ 星耀楼 ↔ 东 3**：2F–4F 连廊两端开洞并留空门厅，可顺畅步行穿过彩虹玻连廊。
   - **星耀楼 & 东三号楼回字形内廊四角贯通**；**小学部 3 段折角走廊全线贯通**（老校区无虚构空中连廊）。
3. **教学楼功能空间去同质化**：
   - **`165` 间标准教室** + **`34` 组男女卫生间**（洗手台、陶瓷盆、龙头、墙镜、男厕 3 座壁挂小便斗与隔板、4+4 格蹲位隔断、蓝/粉标识牌及饮水机）+ **`40` 间教师办公室**（6 工位、显示器、笔记本、5 座文件柜、饮水机、深蓝沙发与四腿茶几）+ 走廊消火栓箱。
4. **星耀楼（东二号楼）：下凹封顶 + 4F 教室环带 + 1F 大型学生食堂**：
   - 中央以 **`Z = 11.6m` 实心防水浅米灰平屋面封顶**，四周 **4F 教室环带抬高至 `16.25m`**，西立面立 **`星耀楼`** 红字。
   - **1F 整层重构为无遮挡大型学生食堂**：**40 套 6 座连体餐桌椅（240 席）**、无柱宽过道、东侧 **32m 明厨亮灶打菜线**（10 档口、彩色菜盆、防飞沫玻璃、菜单灯箱、**`学生食堂`** 红字与后厨排烟罩/蒸饭车）、双排洗手池、立式空调与餐盘回收区。
5. **宿舍区（1/2 号楼独立分离 + 橙框排球场 + 黄框 10 张乒乓球桌）**：
   - **`1号宿舍楼` / `2号宿舍楼`** 独立分离（无虚构连廊）：南向凹廊晾晒阳台、金属护栏、空调外机与风扇格栅、屋顶双排太阳能热水器及 **140 间实例化上下铺宿舍**。
   - **宿舍前生活庭院（按实测标注图）**：东侧（橙框）**1 片标准 `18m × 9m` 室外排球场**；中庭（黄框）**10 张蓝橙室外乒乓球桌（`2 × 5`）**；宿舍门前配置不锈钢晒被架、木质长椅与庭院灯柱。
6. **核心教学与体育场馆**：
   - **L 形蓝色铁皮羽毛球馆（`Way 973975663`）**：冷灰彩钢竖筋墙面 + 天蓝直立锁边人字屋顶 + 南侧主入口雨篷/`羽毛球馆` 立体字 + **4 片室内标准绿色塑胶羽毛球场**。
   - **求索楼（5F）与 SW（`行知`）/ SE（`至善`）对称老校区**、**小学部 3 段折角教学楼（3F）**、**西体育馆（32 段封闭收边银白拱顶）**、**尚德楼（4F）**、**兴国路南侧 6 车道高架** 及 **两排黄色校车队列（SW 9+4 辆、SE 12 辆）**。

## 二、最新验证指标（Blender 5.2 压缩保存）

- 主模型：[houde_real_1to1/houde_real_1to1.blend](houde_real_1to1/houde_real_1to1.blend) — **`5.01 MB`**（贴图全量打包内嵌）
- 实例化数据：**`525` 个网格** | **`165` 间教室** | **`40` 间教师办公室** | **`34` 组卫生间** | **`140` 间学生宿舍** | **`40` 套食堂餐桌（240 席）**
- 上游融合集合：`05E_PhotoMatch_Cinematic_V2` (`True`) | `05F_East3_WestEntrance_PhotoMatch` (`True`)
- 自动化校验：**`0` 越界** | **`0` 树木穿模** | **`0` 警告** | **`0` 错误**
- **漫游方法**：Windows 打开 `.blend`，按 **`Shift + ~`** 进入 Walk Navigation，使用 `WASD` + 鼠标自由漫游。

## 三、目录与一键复现

```powershell
# 一键全量构建融合版（rebuild_01 -> rebuild_02 -> rebuild_03 -> cinematic_v2 -> east3_portal）
blender --background --python houde_real_1to1/rebuild_all_campus.py
```

| 文件 | 作用 |
| :--- | :--- |
| `houde_real_1to1/arch_common.py` | 统一 OSM 坐标、PBR 材质库、真开洞墙体（含 `kind="open"`）、共享教室/宿舍/卫生间/办公室/食堂餐桌/植物工厂 |
| `houde_real_1to1/rebuild_01_site_gate_plaza_sports.py` | 场地、6 处升级校门、高架、体育中心、孔子像广场、400m 跑道与篮球/网球场 |
| `houde_real_1to1/rebuild_02_historic_academic_and_gym.py` | 求索楼、SW/SE 对称翼楼、1/2 号独立宿舍楼、小学部 3 段折角连通教学楼、L 形铁皮羽毛球馆、尚德楼、西体育馆 |
| `houde_real_1to1/rebuild_03_east_modern_complex_and_foliage.py` | 东一号楼、星耀楼（1F 大食堂 + 2F–4F 环通 + 下凹封顶）、东三号楼、连廊、橙框排球场、黄框 10 张乒乓球桌与校车队列 |
| `houde_real_1to1/upgrade_photo_match_cinematic_v2.py` | 上游黄昏 PBR 做旧、香樟树林、路灯、`财富广场` 天际线与曝光平衡（已避让排球场） |
| `houde_real_1to1/upgrade_east3_entrance_photo_match.py` | 上游东三号楼西入口门厅精修 |
| `houde_real_1to1/rebuild_all_campus.py` | 融合版一键全量重建入口 |

## 四、验证渲染图清单（`1600×900` EEVEE，共 22 张）

- **上游实景对照（3 张）**：`real_28_skybridge_twilight_photo_match.png`、`real_29_courtyard_cinematic_overview.png`、`real_30_east3_west_entrance_photo_match.png`
- **全校总览与外景（10 张）**：`real_15`..`real_21`、`real_24`、`real_25_xingyao_badminton_dorms_elementary.png`、`real_26_badminton_hall_and_dorm_showcase.png`
- **室内、连廊、运动与校门（9 张）**：`real_22_classroom_interior_showcase.png`、`real_23_corridor_and_stairwell_interior.png`、`real_27_badminton_interior_courts.png`、`real_28_xingyao_cafeteria_interior.png`、`real_29_dorm_courtyard_volleyball_pingpong.png`、`real_30_teacher_office_interior.png`、`real_31_restroom_interior.png`、`real_32_east_gate_upgrade.png`、`real_33_east_skybridge_walkthrough.png`
