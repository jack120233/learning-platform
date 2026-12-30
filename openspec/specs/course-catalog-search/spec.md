# course-catalog-search Specification

## Purpose
帮助用户在公开课程目录中通过关键词、分类和排序组合查找已上架课程，支持分页浏览和通过网址恢复检索条件，并在不同数据库上提供一致的查询规则。

## Requirements

### Requirement: 1. 组合筛选

课程页 SHALL 统一调用 /courses/search，支持回车、点击搜索及一键清空，网址同步关键词、分类、排序与分页，显示当前关键词和匹配总数。

#### Scenario: 1.1 切换条件

- **WHEN** 用户在后续页更换分类、提交关键词或切换最新发布与最多学习
- **THEN** 保留其他条件并回到第一页，按发布时间或学习人数降序显示结果

### Requirement: 2. 公开课程模糊匹配

系统 SHALL 仅用兼容 PostgreSQL 和 SQLite 的 SQL 查询已上架课程，按空白分词，每个词均须匹配标题、副标题、简介、描述、作者、标签名或分类名之一，按字面匹配百分号、下划线与反斜杠。

#### Scenario: 2.1 跨字段搜索

- **WHEN** 用户输入“Python 基础”
- **THEN** 标题含 python 且标签含基础的已上架课程可命中，仅含一个词的课程、草稿和已归档课程均排除

### Requirement: 3. 稳定排序与列表字段

列表 SHALL 提供可空简介、分类编号及优先采用作者的讲师名。搜索仅接受 published_at、student_count、created_at、rating 排序，默认按发布时间，主值相同按编号降序。

#### Scenario: 3.1 默认排序

- **WHEN** 用户提交未知排序字段并查看无作者的课程
- **THEN** 结果按发布时间稳定排序并显示讲师用户名
