# 学习 Specification

## Purpose
定义学生开始与继续学习、资源播放/预览、学习进度、学习会话、个人学习统计和学习记录行为。接口统一位于 `/api/v1/learning` 与 `/api/v1/users/me/learning-records`，使用 Bearer 登录和 `{ code, message, data }` 响应；学习页、进度同步、会话上报和统计页共同构成前端学习体验。

## Requirements

### Requirement: 1. 开始学习、继续学习与资源访问

系统 SHALL 提供 `POST /api/v1/learning/courses/{course_id}/start`、`GET /api/v1/learning/courses/{course_id}/continue`、`GET /api/v1/learning/resources/{resource_id}/play` 和 `GET /api/v1/learning/resources/{resource_id}/preview`，均要求 Bearer 登录。开始学习返回是否存在进度、最后资源和播放位置；继续学习返回最近一次资源进度，无记录时返回空位置默认值。播放接口返回资源 URL、类型、时长和免费标记；预览接口返回资源 URL 和文件类型。当前后端播放/预览仅校验资源存在，开始/继续接口不校验课程状态；学习会话上报额外限制为已发布课程、课程负责人或管理员，学习页加载课程时 MUST 拒绝非 `published` 课程。学习页选择初始资源的优先级为路由查询参数、继续学习记录、第一个小节资源、第一个章节直属资源。

#### Scenario: 1.1 首次开始学习

- **WHEN** 已登录用户开始一门尚无学习进度的课程
- **THEN** 系统返回 `has_progress=false` 和空的最后资源信息

#### Scenario: 1.2 继续学习

- **WHEN** 已登录用户再次进入有进度的课程
- **THEN** 系统返回最近资源、章节/小节和播放位置

#### Scenario: 1.3 已下架课程进入学习页

- **WHEN** 用户打开状态不是 `published` 的课程学习页
- **THEN** 前端提示课程已下架或删除并返回首页

#### Scenario: 1.4 直接调用播放或预览接口

- **WHEN** 已登录用户直接请求存在的资源播放或预览接口
- **THEN** 当前后端返回资源地址；课程状态和课程归属校验由学习页及会话上报边界补充

### Requirement: 2. 学习进度保存与课程进度计算

系统 SHALL 通过 `POST /api/v1/learning/progress` 保存当前用户对资源的进度，资源不存在时 MUST 返回 404。请求可省略课程、章节、小节，由资源记录补齐；`current_time` 与 `position` 互为兼容字段，未提供百分比时按当前时间/总时长计算，`is_completed=true` 或百分比达到 95% MUST 标记资源完成并记录首次完成时间。同一用户和资源 MUST 只保留一条资源进度记录。保存后系统 SHALL 按课程全部 `is_required=true` 资源的完成比例计算课程进度，并同步更新 `LearningProgress` 和学生可见的 `LearningRecordEntry`；所有必修资源完成时标记课程完成。`GET /api/v1/learning/progress` MUST 至少提供 `course_id` 或 `resource_id`，仅提供资源时返回单个进度对象，否则返回进度列表。

#### Scenario: 2.1 达到完成阈值

- **WHEN** 用户上报某资源进度达到 95% 或显式提交完成
- **THEN** 系统将资源进度标记完成并写入完成时间

#### Scenario: 2.2 课程进度按必修资源计算

- **WHEN** 课程有多个必修资源且用户只完成其中一部分
- **THEN** 课程进度等于已完成必修资源数除以必修资源总数

#### Scenario: 2.3 全部必修资源完成

- **WHEN** 用户完成课程全部必修资源
- **THEN** 课程进度为 100% 并记录课程完成时间

#### Scenario: 2.4 缺少查询条件

- **WHEN** 查询进度时既未提供 `course_id` 也未提供 `resource_id`
- **THEN** 系统返回校验错误

### Requirement: 3. 学习会话上报与幂等

系统 SHALL 通过 `POST /api/v1/learning/sessions` 保存学习会话事实，不直接替代进度快照。会话 MUST 包含 `session_id`、资源、开始/结束时间、有效时长和结束原因；结束时间不得早于开始时间，有效时长不得为负数，仅支持 video、audio、document、image 资源。后端 MUST 将有效时长限制在提交值、墙钟时长、资源类型上限（文档 20 分钟、图片 5 分钟）和媒体时长之内。`session_id` 全局唯一且幂等：同一用户同一资源重复提交时返回 `duplicate=true`，只保留更大的有效时长、结束位置和进度，不创建重复会话；不同用户或不同资源复用同一 `session_id` MUST 拒绝。前端 MUST 为每次资源学习生成会话 ID，媒体播放按有效播放时间累计，文档闲置 5 分钟后超时结束，失败或离线会话进入本地重试队列并在恢复网络后重试。

#### Scenario: 3.1 首次上报会话

- **WHEN** 用户完成一次有效的视频学习会话
- **THEN** 系统保存会话并返回接受的时长和 `duplicate=false`

#### Scenario: 3.2 重复上报同一会话

- **WHEN** 客户端重试已成功上报的同一 `session_id`
- **THEN** 系统返回 `duplicate=true` 且不重复累计时长

#### Scenario: 3.3 会话时长超限

- **WHEN** 客户端提交超过墙钟时长或资源类型上限的有效时长
- **THEN** 系统按允许的最小上限保存

#### Scenario: 3.4 离线或页面关闭

- **WHEN** 会话上报失败或页面关闭
- **THEN** 前端将会话加入本地重试队列，并在恢复网络或下次进入学习页时重试

### Requirement: 4. 学生个人统计与学习记录

学生个人统计接口 MUST 仅允许 `student` 角色访问：`GET /api/v1/learning/statistics/me/overview` 返回累计与近 7 天有效时长、在学/已完成课程数、连续学习天数和活跃天数；`GET /api/v1/learning/statistics/me/trend` 支持 `7d`/`30d` 并补齐每日零值；`GET /api/v1/learning/statistics/me/course-distribution` 返回在学与已完成课程数。学习记录接口 `GET /api/v1/users/me/learning-records` 仅返回当前用户可见记录，支持 `recent_7`/`recent_30`/`all` 与分页，按最近学习时间降序，无记录表数据时回退资源进度；`POST /api/v1/users/me/learning-records/delete` 仅隐藏自己的记录，不改变进度和统计，空列表、他人或不存在的记录 MUST 拒绝。学习统计页展示概览、趋势、课程分布和记录列表，已下架课程不可继续学习。

#### Scenario: 4.1 学生查看统计

- **WHEN** 学生打开学习统计页
- **THEN** 页面加载概览、7 天或 30 天趋势、课程分布和学习记录

#### Scenario: 4.2 非学生访问个人统计

- **WHEN** 教师或管理员调用学生个人统计接口
- **THEN** 系统返回禁止访问错误

#### Scenario: 4.3 隐藏学习记录

- **WHEN** 学生删除自己的可见学习记录
- **THEN** 记录从列表隐藏，但学习进度和统计保持不变

#### Scenario: 4.4 删除非法记录

- **WHEN** 学生提交空编号、他人记录或不存在的记录编号
- **THEN** 系统拒绝请求且不隐藏任何记录

### Requirement: 5. 学习页交互与进度同步

学习页 MUST 要求登录，加载课程后按路由参数、继续学习记录或首个资源确定当前资源；视频/音频支持播放、暂停、进度恢复和结束后自动进入下一资源，文档支持 PDF/DOCX/PPTX 预览及 Markdown/文本读取，图片和文档打开后自动标记完成。前端进度同步 SHALL 在播放器时间更新时只更新内存，在播放中每 30 秒且位置变化至少 5 秒时上报，在暂停、切换资源、离开页面和播放结束时立即上报；页面关闭时尝试通过 `sendBeacon` 上报，网络恢复后重试离线队列。切换资源前 MUST 先保存当前进度并结束当前学习会话。

#### Scenario: 5.1 选择初始资源

- **WHEN** 用户进入学习页且路由带有资源参数
- **THEN** 页面优先打开该资源，否则打开继续学习资源或首个可用资源

#### Scenario: 5.2 视频播放结束

- **WHEN** 视频播放到结尾
- **THEN** 页面标记资源完成、保存进度并结束会话，然后提示并自动进入下一资源

#### Scenario: 5.3 切换资源

- **WHEN** 用户点击另一章节、小节或资源
- **THEN** 页面先保存当前进度并结束当前会话，再加载目标资源

#### Scenario: 5.4 离线与恢复

- **WHEN** 网络断开后恢复
- **THEN** 页面恢复周期同步并重试离线进度和会话队列
