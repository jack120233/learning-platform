# 认证 Specification

## Purpose
定义在线学习平台的注册、登录、令牌刷新、退出、邮箱验证码、密码找回以及前端登录态与路由权限行为。认证接口统一位于 `/api/v1/auth`，成功响应使用 `{ code, message, data }`；除注册、登录、刷新、验证码、发送邮箱验证码和重置密码外，接口均要求 Bearer 访问令牌。

## Requirements

### Requirement: 1. 注册与角色初始状态

系统 SHALL 通过 `POST /api/v1/auth/register` 创建用户：用户名长度为 2-50 个字符，邮箱必须有效，密码长度为 6-50 个字符且至少包含大写字母或数字，可选手机号、确认密码、真实姓名和 `student`/`teacher` 角色。用户名、邮箱或手机号重复时 MUST 拒绝注册。学生注册后状态为 `active`；教师注册后状态为 `pending`，并创建 `pending` 状态的教师审核记录。成功响应的 `data` 包含 `access_token`、`refresh_token`、`token_type`、`expires_in` 和 `user`，前端注册封装将嵌套用户字段转换为扁平登录信息。

#### Scenario: 1.1 学生注册成功

- **WHEN** 新用户以有效信息注册为 `student`
- **THEN** 系统创建 `active` 用户并返回登录令牌和用户信息
- **AND** 前端保存登录信息并进入首页

#### Scenario: 1.2 教师注册待审核

- **WHEN** 新用户以有效信息注册为 `teacher`
- **THEN** 系统创建 `pending` 用户和待审核记录并返回登录令牌
- **AND** 前端提示教师申请已提交

#### Scenario: 1.3 重复账号

- **WHEN** 注册请求使用已存在的用户名、邮箱或手机号
- **THEN** 系统返回冲突错误且不创建新用户

### Requirement: 2. 登录、账号状态与失败锁定

系统 SHALL 通过 `POST /api/v1/auth/login` 接受邮箱或手机号（请求字段为 `username`，兼容 `login_id`）和密码，并返回与注册相同的令牌及用户结构。邮箱按大小写不敏感匹配，手机号按数字匹配；凭据错误 MUST 返回统一认证错误。连续密码错误达到 5 次后账号锁定 30 分钟；`active` 用户和 `pending` 教师可以登录，其他禁用状态 MUST 拒绝。`remember_me` 为真时刷新令牌有效期使用 30 天，否则使用 7 天；访问令牌默认有效期 24 小时。图形验证码接口 `GET /api/v1/auth/captcha` 当前会签发 `captcha_key` 和 Base64 图片，但登录与发送邮箱验证码流程当前未强制校验验证码字段。

#### Scenario: 2.1 正常登录

- **WHEN** 用户提交正确的邮箱或手机号与密码
- **THEN** 系统返回访问令牌、刷新令牌和用户信息
- **AND** 前端按管理员权限或普通用户规则跳转

#### Scenario: 2.2 待审核教师登录

- **WHEN** `pending` 教师使用正确凭据登录
- **THEN** 系统允许登录，但该用户的有效角色按学生处理

#### Scenario: 2.3 密码错误与锁定

- **WHEN** 用户连续输入错误密码达到配置的最大次数
- **THEN** 系统锁定账号并返回锁定错误

#### Scenario: 2.4 当前验证码边界

- **WHEN** 客户端登录或发送邮箱验证码时携带图形验证码字段
- **THEN** 当前实现不因该字段缺失或错误而拒绝请求

### Requirement: 3. 令牌刷新、退出与前端会话恢复

系统 SHALL 通过 `POST /api/v1/auth/refresh` 校验刷新令牌的 JWT 类型、数据库记录、撤销状态、过期时间和用户状态，成功后只返回新的访问令牌。`POST /api/v1/auth/logout` MUST 要求 Bearer 访问令牌；提供 `refresh_token` 时只撤销该用户的指定刷新令牌，未提供时撤销该用户全部刷新令牌。前端请求拦截器 MUST 为受保护请求注入 `Authorization: Bearer <access_token>`；收到 401 时最多刷新一次并重试原请求，刷新失败时清除本地登录态并跳转登录页。

#### Scenario: 3.1 刷新访问令牌

- **WHEN** 客户端提交未撤销且未过期的刷新令牌
- **THEN** 系统返回新的访问令牌并保持原刷新令牌

#### Scenario: 3.2 已撤销刷新令牌

- **WHEN** 客户端提交已撤销或已过期的刷新令牌
- **THEN** 系统拒绝刷新并返回认证错误

#### Scenario: 3.3 401 自动恢复

- **WHEN** 受保护请求因访问令牌失效返回 401
- **THEN** 前端尝试刷新令牌并重试一次原请求
- **AND** 刷新失败时清理令牌、用户信息和权限缓存后跳转 `/login`

#### Scenario: 3.4 退出登录

- **WHEN** 已登录用户调用退出接口
- **THEN** 系统撤销对应刷新令牌并清除前端登录态

### Requirement: 4. 邮箱验证码与密码重置

系统 SHALL 通过 `POST /api/v1/auth/send-email-code` 按 `register` 或 `reset_password` 用途发送 6 位邮箱验证码：注册用途拒绝已注册邮箱，重置用途拒绝未注册邮箱，同一邮箱 1 分钟内不得重复发送，验证码默认 10 分钟有效。当前实现将验证码写入服务端日志，不执行真实邮件投递。`POST /api/v1/auth/reset-password` 的后端契约当前要求 `{ email, code, new_password }`，校验未使用且未过期的重置验证码后更新密码、清除登录失败状态并撤销该用户全部刷新令牌。当前前端 `ResetPasswordRequest` 仍发送 `{ username, email_code, new_password, confirm_password }`，与后端 schema 不一致，按当前前端请求会因缺少 `email`/`code` 校验失败。

#### Scenario: 4.1 发送重置验证码

- **WHEN** 用户为已注册邮箱请求 `reset_password` 验证码
- **THEN** 系统生成并保存有效验证码，返回成功响应

#### Scenario: 4.2 使用有效验证码重置密码

- **WHEN** 客户端按后端契约提交邮箱、验证码和新密码
- **THEN** 系统更新密码、标记验证码已使用并撤销全部刷新令牌

#### Scenario: 4.3 当前前端字段差异

- **WHEN** 前端找回密码页按当前 `ResetPasswordRequest` 发送 `username` 和 `email_code`
- **THEN** 后端按当前 schema 返回校验错误，直到前后端字段完成对齐

### Requirement: 5. 前端登录态与路由权限

前端 SHALL 以 `useUserStore()` 作为登录态、用户信息、令牌和权限编码的单一入口。登录成功后 MUST 保存用户、访问令牌、刷新令牌并加载 `/api/v1/users/me/permissions`；权限编码用于教师中心、管理员入口和受保护路由判断。未登录访问 `requiresAuth` 路由时 MUST 跳转 `/login` 并携带原路径；已登录用户访问登录、注册或找回密码页时 MUST 跳转首页。`pending` 教师的有效权限按学生处理；教师中心还要求实际教师角色和 `teacher.course` 权限，管理员入口要求相应管理员权限。

#### Scenario: 5.1 未登录访问受保护页面

- **WHEN** 未登录用户打开学习页、个人中心或管理后台
- **THEN** 路由守卫跳转登录页并保留 `redirect` 查询参数

#### Scenario: 5.2 权限不足

- **WHEN** 已登录用户缺少目标路由要求的权限编码
- **THEN** 路由守卫阻止进入并返回首页或可用入口

#### Scenario: 5.3 待审核教师权限

- **WHEN** `pending` 教师登录后访问教师中心
- **THEN** 系统不授予教师管理权限，按学生权限处理

#### Scenario: 5.4 已登录访问认证页

- **WHEN** 已登录用户打开 `/login`、`/register` 或 `/forgot-password`
- **THEN** 路由守卫跳转首页
