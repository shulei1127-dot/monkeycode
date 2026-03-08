# Requirements Document

## Introduction

本背单词应用是一款基于 Flask 框架的网页应用，帮助用户通过科学记忆方法学习英语单词。应用提供单词书选择、每日单词推送、拼写测试、记忆曲线复习等功能，支持夜间模式和学习数据导出。

## Glossary

- **单词书 (Word Book)**: 包含一组相关单词的学习集合，如 CET-4、CET-6、GRE 等
- **每日单词 (Daily Word)**: 系统每日向用户推送的新单词
- **拼写测试 (Spelling Test)**: 用户根据中文释义拼写英文单词的测验形式
- **记忆曲线 (Memory Curve)**: 基于艾宾浩斯遗忘曲线设计的复习算法
- **学习数据 (Learning Data)**: 用户的单词学习记录、进度统计等数据
- **夜间模式 (Dark Mode)**: 降低页面亮度以减少眼睛疲劳的显示模式

## Requirements

### Requirement 1: 单词书选择功能

**User Story:** AS 单词学习者, I want 选择不同的单词书进行学习, so that 我可以根据自己的需求学习特定范围的单词

#### Acceptance Criteria

1. WHEN 用户进入单词书选择页面, 系统 SHALL 显示所有可用的单词书列表
2. WHEN 用户点击某个单词书, 系统 SHALL 展示该单词书的基本信息（单词数量、难度等级、预计完成时间）
3. WHEN 用户确认选择单词书, 系统 SHALL 将用户选择的单词书ID存储到用户资料中
4. IF 用户已经选择过单词书, THEN 系统 SHALL 在下次访问时默认显示已选择的单词书

### Requirement 2: 每日单词推送功能

**User Story:** AS 单词学习者, I want 每天学习新单词, so that 我可以持续积累词汇量

#### Acceptance Criteria

1. WHEN 用户访问每日学习页面, 系统 SHALL 根据用户当前进度推送当日应学习的单词
2. WHEN 每日学习开始时, 系统 SHALL 显示当日学习目标（学习数量）
3. WHILE 用户正在学习, 系统 SHALL 展示单词的英文、发音（音标）和中文释义
4. WHEN 用户点击"下一个", 系统 SHALL 切换到下一个单词
5. IF 用户当日学习完成, 系统 SHALL 显示学习完成提示和统计信息
6. IF 用户中断学习, 系统 SHALL 保存当前学习进度

### Requirement 3: 拼写测试功能

**User Story:** AS 单词学习者, I want 通过拼写练习巩固记忆, so that 我可以记住单词的正确拼写

#### Acceptance Criteria

1. WHEN 用户进入拼写测试页面, 系统 SHALL 从用户已学过的单词中随机抽取测试题目
2. WHEN 测试开始, 系统 SHALL 显示中文释义和例句，隐藏英文单词
3. WHEN 用户输入拼写答案并提交, 系统 SHALL 立即显示正确/错误反馈
4. IF 用户拼写正确, 系统 SHALL 记录该单词为"已掌握"
5. IF 用户拼写错误, 系统 SHALL 显示正确拼写，并将该单词加入复习队列
6. WHEN 测试完成, 系统 SHALL 显示正确率统计和错词列表

### Requirement 4: 记忆曲线复习功能

**User Story:** AS 单词学习者, I want 根据记忆曲线科学复习已学单词, so that 我可以高效保持长期记忆

#### Acceptance Criteria

1. WHEN 用户进入复习页面, 系统 SHALL 根据艾宾浩斯遗忘曲线计算今日应复习的单词列表
2. WHEN 复习开始, 系统 SHALL 依次展示单词让用户回忆
3. WHEN 用户点击"显示答案", 系统 SHALL 展示单词的完整信息
4. WHEN 用户选择记忆程度（认识/模糊/忘记）, 系统 SHALL 根据选择调整下次复习时间
5. IF 今日无复习任务, 系统 SHALL 显示"今日复习已完成"的提示
6. WHILE 用户在复习过程中, 系统 SHALL 实时显示复习进度

### Requirement 5: 页面设计与夜间模式

**User Story:** AS 单词学习者, I want 简洁清爽的界面并支持夜间模式, so that 我可以在不同光线环境下舒适地学习

#### Acceptance Criteria

1. WHEN 用户首次访问, 系统 SHALL 默认显示浅色主题
2. WHEN 用户点击夜间模式切换按钮, 系统 SHALL 立即切换到对应的主题
3. WHEN 主题切换时, 系统 SHALL 保持用户的主题偏好设置
4. WHILE 用户浏览, 页面 SHALL 保持简洁清爽，不显示冗余信息
5. IF 用户刷新页面, 系统 SHALL 记住用户上次选择的主题

### Requirement 6: 学习数据导出功能

**User Story:** AS 单词学习者, I want 导出我的学习数据, so that 我可以备份或分析我的学习进度

#### Acceptance Criteria

1. WHEN 用户点击"导出数据"按钮, 系统 SHALL 生成包含所有学习记录的 CSV 文件
2. IF 用户选择特定时间范围, 系统 SHALL 只导出该时间段内的学习记录
3. WHEN 导出完成, 系统 SHALL 自动下载文件到用户设备
4. IF 导出过程中发生错误, 系统 SHALL 显示错误提示信息

### Requirement 7: 用户进度跟踪

**User Story:** AS 单词学习者, I want 查看我的学习进度和统计, so that 我可以了解自己的学习情况

#### Acceptance Criteria

1. WHEN 用户访问个人中心, 系统 SHALL 显示学习统计（已学单词数、连续学习天数、今日学习数）
2. WHEN 用户查看学习记录, 系统 SHALL 以图表形式展示学习趋势
3. WHILE 用户在学习, 系统 SHALL 在页面顶部显示简洁的进度指示

