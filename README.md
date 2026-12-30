# 从零开始，边学边做

一个陪你进入陌生领域的 Codex Skill。拿手头的一件事开工，一次弄懂一个关键选择。每次有新发现，就把最能帮你想起来的几个词和它们的关系补到同一张思维导图上。换个场景，再试试能否自己做出判断。

**v2.0.0** 沿用 `$engineering-test-workflow` 调用名和原有工程入口。学习写作、摄影、编程或一门陌生课程时，直接带上问题或材料即可。

## 试着这样开始

> $engineering-test-workflow 我从没学过摄影。朋友站在河边朝右看，照片怎么裁才自然？拿这张照片带我做，每次只讲一点。

先比较两种裁法，看看眼睛会顺着哪里走，再试人物转头后怎么裁。后来画漫画，车没有眼睛，也能用运动方向判断该往哪里留空间。两次练习就这样连到了一起。

```mermaid
flowchart LR
  space["画面留白"] -->|参考| gaze["视线"]
  space -->|参考| motion["运动"]
  gaze -->|指向| front["前方"]
  motion -->|指向| front
  front -->|留宽| ease["舒展"]
  front -->|收窄| tension["压迫"]
```

[逐轮看这张图怎么长出来](examples/framing/README.md) · [回看例子和反例](examples/framing/learning-notes.md) · [下次从哪里接](examples/framing/handoff.md)

> $engineering-test-workflow 我不会写故事，想把“我很想家”写成一个小片段。先和我改一句，再让我试另一种情绪。

> $engineering-test-workflow 我第一次学数据库，手头有一个小书单。带我做出借阅记录，遇到新词当场解释。我想下次接着学。

> $engineering-test-workflow 这次以整理为主。请把散落的课程笔记按知识关联整理一下，保留来源，标出让我最容易混淆的地方。

## 一次学习怎么推进

先弄清你想独立完成什么、已经会什么。拿现有材料示范一次，然后一起做一个小选择。遇到困难就回到具体例子，只补当前需要的基础。能做了就换个条件，让你判断原来的办法何时还管用。已经选过「边带边做」或「以整理为主」就沿用，随时可以切换。

短问答可以直接在对话里看图。长期学习把下面的文件放在自己的主题目录，换会话时告诉 Codex 目录位置即可。

| 文件 | 什么时候打开 |
| --- | --- |
| [AGENTS.md](assets/learning/AGENTS.md) | 从项目入口恢复工作习惯 |
| [roadmap.md](assets/learning/roadmap.md) | 看目标、当前阶段和下一步为什么这么排 |
| [mind-map.md](assets/learning/mind-map.md) | 忘了一个概念时，扫一眼关键词和关系 |
| [learning-notes.md](assets/learning/learning-notes.md) | 找回算例、解释、当时的错误和例外 |
| [handoff.md](assets/learning/handoff.md) | 找到上一次的作品、独立做过的部分和待解的问题 |

图随学习对话更新。同义词合并，新联系连到旧节点，纠错时改掉原来的错误连线。GitHub 可直接预览 Mermaid 图，阅读器不支持时可以让 Codex 在对话中画文字图。

## 安装与更新

在 Windows PowerShell 中安装 GitHub 版本。

```powershell
$skillHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $env:USERPROFILE '.codex' }
$skill = Join-Path $skillHome 'skills/engineering-test-workflow'
git clone https://github.com/crepto-qqq/engineering-test-workflow.git $skill
```

已有 Git 安装时在原目录运行 `git pull --ff-only`。也可以从 [Releases](https://github.com/crepto-qqq/engineering-test-workflow/releases) 下载发行包，将其中的 `engineering-test-workflow` 目录放入 Codex 的 `skills` 目录。打开新会话，输入 `$engineering-test-workflow` 加上想做的事。

学习本身无需额外安装 Python 或画图工具。通常直接告诉 Codex 把学习项目放在哪里即可。要手动建档时，在 Skill 安装目录中运行以下命令，示例把项目放到用户主目录。

```powershell
& ./scripts/Initialize-Project.ps1 -Mode Learning -ProjectPath (Join-Path $HOME 'Learning/构图练习')
```

建档只补缺失的模板，已有同名文件保留。没有 PowerShell 时也可以复制[学习模板](assets/learning)。请将实际学习与工程资料保存在 Skill 仓库之外。

## 应用场景之一 · 工程测试与验证

> $engineering-test-workflow 我第一次接手风扇转速验证。先带我确认哪些轮次能参与计算，再依据实测数据出报告。

原来的[八份工程模板](assets/templates)和 `Initialize-TestProject.ps1` 继续可用。按[完整流程](references/engineering.md)确认要求、准备设备、逐轮留证、处理异常、出报告并交接。边学边做时可以在原项目增加导图。

数值判定用 Python 3.9+ 标准库。在 Skill 目录执行下面的命令，用[虚构风扇项目](examples/fictional-fan/project/report.md)复算。每次运行用新输出目录。

```powershell
$data = './examples/fictional-fan/project/evidence'
$out = Join-Path $HOME 'fan-report-01'
python ./scripts/bench.py $out --checks "$data/checks.csv" --readings "$data/readings.csv" --title "Fan speed"
```

打开输出目录中的 `report.html` 查看或打印，`report.json` 保留逐条证据。F-01 的有效平均值为 1990 rpm，F-02 为 1810 rpm，后者低于下限 40 rpm。脚本成功完成计算时，报告仍可判为 `FAIL`。现场条件与排除理由见[原始记录](examples/fictional-fan/project/evidence/input.md)。

[用自己的数据](references/bench.md) · [CSV 列和判定规则](references/input-guide.md) · [工程路线图](examples/fictional-fan/project/roadmap.md)

文档分工和跨聊天交接方式参考了 [skJack/research-workflow](https://github.com/skJack/research-workflow)。本项目的工作流、脚本和模板为原创。
