# 课程内容与上传 Specification

## Purpose
定义 Course → Chapter → Section → Resource 四级课程内容结构、章节/小节/资源维护、配套资料以及统一文件上传和分片上传行为。课程基本信息和发布条件由课程管理与讲师课程流程规格覆盖；本规格聚焦内容归属、已发布编辑保护、排序、上传限制、分片完整性和上传 URL 处理。

## Requirements

### Requirement: 1. 章节、小节与资源的归属和编辑保护

系统 SHALL 提供章节、小节和资源接口：章节列表 `GET /api/v1/courses/{course_id}/chapters`、小节列表 `GET /api/v1/courses/{course_id}/chapters/{chapter_id}/sections` 可公开读取；创建、更新、删除和排序 MUST 要求 Bearer 登录，并校验课程存在、当前用户是课程负责人且课程未发布。章节删除 MUST 在小节存在时拒绝；小节删除 MUST 在资源存在时拒绝。所有更新和删除 MUST 校验章节、小节、资源与 URL 中课程/章节/小节的归属关系，不得跨课程操作。章节和小节排序 MUST 接收完整、无重复的编号集合，并按提交顺序写入 `1..N`；空集合、重复编号或缺少现有项 MUST 拒绝。

#### Scenario: 1.1 负责人维护章节

- **WHEN** 课程负责人对未发布课程创建、更新或删除章节
- **THEN** 系统保存变更并返回统一成功响应

#### Scenario: 1.2 已发布课程内容保护

- **WHEN** 负责人尝试修改已发布课程的章节、小节或资源
- **THEN** 系统拒绝并提示先下架课程

#### Scenario: 1.3 删除包含子项的章节或小节

- **WHEN** 负责人删除仍有小节或资源的章节/小节
- **THEN** 系统拒绝删除并保留原有子项

#### Scenario: 1.4 排序集合不完整

- **WHEN** 客户端提交重复、缺失或空的章节/小节排序编号
- **THEN** 系统拒绝排序且不改变原顺序

### Requirement: 2. 资源创建与响应字段

资源 SHALL 可挂在章节直属位置或小节下；章节直属资源使用 `section_id=null`，小节资源 MUST 同时匹配课程、章节和小节。`POST /api/v1/courses/{course_id}/chapters/{chapter_id}/resources` 与 `POST /api/v1/courses/{course_id}/sections/{section_id}/resources` 接受标题或文件名、类型、文件 URL、大小、时长、排序、免费试看和是否必修字段，默认 `is_required=true`。系统 MUST 按文件扩展名、URL 或文件名规范化资源类型，并在响应中同时提供 `id`/`resource_id`、`type`/`resource_type`、`title`/`file_name` 等兼容字段。新增或删除资源后，小节资源数、章节/小节/课程视频时长 MUST 同步更新。

#### Scenario: 2.1 上传章节直属资源

- **WHEN** 负责人为未发布课程章节创建资源
- **THEN** 系统保存 `section_id=null` 的资源并返回资源详情

#### Scenario: 2.2 上传小节资源

- **WHEN** 负责人为匹配的课程、章节和小节创建资源
- **THEN** 系统保存资源并更新小节资源计数及视频时长

#### Scenario: 2.3 路径归属不匹配

- **WHEN** 请求中的课程、章节或小节不属于同一层级
- **THEN** 系统返回资源、章节或小节不存在错误

### Requirement: 3. 上传权限、类型与大小策略

统一上传接口 SHALL 位于 `/api/v1/upload`：`POST /file`、`POST /init`、`POST /chunk`、`POST /complete` 要求 Bearer 登录，且当前用户状态为 `active`、有效角色为 `teacher` 或 `admin`；`POST /avatar` 和 `POST /feedback-image` 要求 `active` 用户。上传响应 MUST 包含 `file_name`、`file_url`、`url`、`file_size` 和 `content_type`。图片仅允许 JPG/JPEG/PNG，普通上传上限 10MB；文档、视频、音频普通上传上限 500MB；分片上传总大小上限 5GB。空文件、不支持的扩展名/MIME、超出限制的文件 MUST 拒绝。文件保存至运行时上传目录，返回 `/uploads/...` 形式的相对 URL；前端展示时按部署基础路径规范化，提交表单时保留后端原始 URL。

#### Scenario: 3.1 普通上传

- **WHEN** 教师上传不超过 500MB 的受支持文档、音视频或不超过 10MB 的图片
- **THEN** 系统保存文件并返回统一文件信息

#### Scenario: 3.2 超出普通上传阈值

- **WHEN** 教师上传大于 500MB 且不超过 5GB 的受支持文件
- **THEN** 前端选择分片上传而不是普通上传

#### Scenario: 3.3 超出总上限

- **WHEN** 文件大于 5GB
- **THEN** 前端阻止上传并提示文件大小不能超过 5GB

#### Scenario: 3.4 无上传权限

- **WHEN** 学生、待审核教师或非活跃用户调用课程文件上传接口
- **THEN** 系统返回禁止访问错误

### Requirement: 4. 分片上传协议与完整性

分片上传 SHALL 通过 `POST /init` 创建任务并返回 `upload_id`、`chunk_size` 和 `total_chunks`；`POST /chunk` 保存指定索引且非空的分片；`POST /complete` 校验文件名、总片数、全部分片存在及合并后文件大小后生成最终文件。已完成或正在合并的任务 MUST 拒绝继续上传；片索引越界、任务不存在、分片缺失、文件名或总片数不一致、合并大小不一致 MUST 拒绝。前端当前以 10MB 分片、最多 3 个并发分片上传，并在完成后创建课程资料或学习资源记录。

#### Scenario: 4.1 完整分片合并

- **WHEN** 客户端上传全部分片并按初始化信息完成上传
- **THEN** 系统合并并返回最终文件信息，同时清理临时分片目录

#### Scenario: 4.2 分片缺失

- **WHEN** 客户端在存在缺失分片时调用完成接口
- **THEN** 系统拒绝合并并保留任务供重试

#### Scenario: 4.3 重复完成或并发写入

- **WHEN** 已完成任务再次上传分片或调用完成接口
- **THEN** 系统拒绝并提示任务已完成

### Requirement: 5. 课程配套资料

课程配套资料 SHALL 通过 `POST /api/v1/courses/{course_id}/materials` 创建，支持 multipart 文件或 JSON 元数据；创建和删除 MUST 要求有效教师或管理员身份，并由服务层校验当前用户是课程负责人且课程未发布。`DELETE /api/v1/courses/{course_id}/materials/{material_id}` 与兼容的 POST 删除路径 MUST 执行相同权限和状态校验。内容管理页 SHALL 支持资料上传、文件名/大小展示和删除，并按 500MB/5GB 阈值选择普通或分片上传。当前页面提示“最多 10 个”，但现有前后端上传逻辑未实现数量硬限制。

#### Scenario: 5.1 上传资料

- **WHEN** 负责人为未发布课程上传受支持的资料文件
- **THEN** 系统保存文件并创建配套资料记录，页面显示文件名和大小

#### Scenario: 5.2 删除资料

- **WHEN** 负责人删除未发布课程的配套资料
- **THEN** 系统删除资料记录并从页面列表移除

#### Scenario: 5.3 已发布课程资料保护

- **WHEN** 负责人尝试为已发布课程添加或删除资料
- **THEN** 系统拒绝并提示先下架课程

### Requirement: 6. 上传文件访问与删除清理

前端 SHALL 通过 `normalizeUploadUrl` 将 `/uploads/...` 相对路径和指向 `/uploads/` 的绝对 URL 转换为当前部署基础路径下的访问地址，其他 URL 保持原样；课程封面、资料预览、下载和资源播放 MUST 使用该规范化地址。删除课程时，系统 SHALL 收集封面、配套资料和资源文件 URL，只对位于本地上传目录、且排除当前课程后没有其他课程引用的文件登记删除；外部 URL 和被其他课程共享的文件 MUST 保留。文件删除在数据库事务提交后执行。

#### Scenario: 6.1 部署前缀下的文件访问

- **WHEN** 页面在带基础路径的部署环境访问 `/uploads/files/a.pdf`
- **THEN** 前端生成带当前基础路径的可访问 URL

#### Scenario: 6.2 删除共享或外部文件

- **WHEN** 删除课程时文件仍被其他课程引用或 URL 指向外部地址
- **THEN** 系统不删除该文件

#### Scenario: 6.3 删除独占本地文件

- **WHEN** 删除课程后某本地文件不再被任何课程引用
- **THEN** 系统在事务提交后删除该文件
