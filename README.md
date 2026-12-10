# 陌生任务与领域上手 Skill

第一次接手任务或学习陌生领域时，用这个 Skill 判断任务类型、理解判断依据、梳理目标和第一步。你可以指定类别。工程测试与验证是首个完整工作流，覆盖交付要求、开测准备、执行留证、报告和交接。

## 在 Windows 上安装

在 PowerShell 中运行以下命令。若已安装，可在既有 Git 检出目录运行 `git pull --ff-only` 更新。

```powershell
$skillHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $env:USERPROFILE '.codex' }
git clone https://github.com/crepto-qqq/engineering-test-workflow.git (Join-Path $skillHome 'skills/engineering-test-workflow')
```

在 Codex 输入 `$engineering-test-workflow`，并附上任务原文、学习目标或手头资料。

> $engineering-test-workflow 我想从零了解图像传感器。帮我明确入门目标，告诉我第一步学什么。

> $engineering-test-workflow 我第一次接手风扇转速验证。这是任务说明和测试记录，请帮我确认交付要求，边带边做。

Agent 会询问「边带边做」或「以整理为主」，可随时切换。边带边做时，每步说明为什么现在做、怎样算做完。技术术语或缩写首次出现时，当场用白话解释它是什么、与当前步骤有什么关系。有项目文件时，换聊天后从项目目录和其中的 `AGENTS.md`、`handoff.md` 续接。看整个项目做到哪里时，打开 `roadmap.md`。

## 工程测试模板

| 文件 | 用途 |
| --- | --- |
| `AGENTS.md` | 项目入口和文档索引 |
| `roadmap.md` | 从接手到交付的步骤、理由、依赖、完成标志和进度 |
| `requirements.md` | 对象、交付物、要求、验收和出处 |
| `test-plan.md` | 测试方法、条件、样品配置和开测清单 |
| `test-log.md` | 执行记录、异常、复测和证据位置 |
| `report.md` | 汇总结果、证据和交付状态 |
| `handoff.md` | 工作方式、进展、阻塞和下一步 |
| `learning-notes.md` | 可复用的概念、判断依据和经验 |

空白模板在 [assets/templates](assets/templates)。Agent 会为工程测试项目生成整套模板，已有文件可以接着使用。真实项目请放在单独的工作目录。

## 工程测试示例

虚构风扇案例提供[原始输入](examples/fictional-fan/project/evidence/input.md)和[填好的项目](examples/fictional-fan/project)。输入含任务说明、验收条件和现场记录，项目展示无效轮次、复测、有效但超限的结果以及交接。 [示例路线图](examples/fictional-fan/project/roadmap.md)

文档分工和跨聊天交接方式参考了 [skJack/research-workflow](https://github.com/skJack/research-workflow)。本项目的工作流、脚本和模板为原创。
