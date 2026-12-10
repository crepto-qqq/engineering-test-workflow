# 工程测试交付 Skill

接到陌生任务后，先判断它属于哪一类，再给出判断依据。用户可以指定类别。工程测试与验证有完整流程，可从澄清交付物、准备条件、记录测试，一直走到报告和交接。

## 在 Windows 上安装

在 PowerShell 中运行以下命令。若已安装，可在既有 Git 检出目录运行 `git pull --ff-only` 更新。

```powershell
$skillHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $env:USERPROFILE '.codex' }
git clone https://github.com/crepto-qqq/engineering-test-workflow.git (Join-Path $skillHome 'skills/engineering-test-workflow')
```

在 Codex 输入 `$engineering-test-workflow`，并附上任务原文和可用资料。例如：

> $engineering-test-workflow 我第一次接手风扇转速验证。这是任务说明和测试记录，请帮我确认交付要求，边带边做。

Agent 会询问「边带边做」或「以整理为主」。两种方式使用同一套项目文件，可随时切换。换聊天后，从项目目录和其中的 `AGENTS.md`、`handoff.md` 续接。

## 模板

| 文件 | 用途 |
| --- | --- |
| `AGENTS.md` | 项目入口和文档索引 |
| `requirements.md` | 对象、交付物、要求、验收和出处 |
| `test-plan.md` | 测试方法、条件、样品配置和开测清单 |
| `test-log.md` | 执行记录、异常、复测和证据位置 |
| `report.md` | 汇总结果、证据和交付状态 |
| `handoff.md` | 工作方式、进展、阻塞和下一步 |
| `learning-notes.md` | 可复用的概念、判断依据和经验 |

空白模板在 [assets/templates](assets/templates)。Agent 会为工程测试项目生成整套模板，已有文件可以接着使用。真实项目请放在单独的工作目录。

## 从示例开始

虚构风扇案例提供[原始输入](examples/fictional-fan/project/evidence/input.md)和[填好的项目](examples/fictional-fan/project)。输入含任务说明、验收条件和现场记录，项目展示无效轮次、复测、有效但超限的结果以及交接。

文档分工和跨聊天交接方式参考了 [skJack/research-workflow](https://github.com/skJack/research-workflow)。本项目的工作流、脚本和模板为原创。
