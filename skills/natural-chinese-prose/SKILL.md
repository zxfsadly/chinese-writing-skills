---
name: natural-chinese-prose
description: Diagnose and revise template-like Chinese narrative prose, including over-explanation, viewpoint drift, decorative detail, and monotonous paragraph rhythm. Use for fiction or narrative prose revision while preserving plot, voice, and established facts.
---

# 自然中文叙事

把“像 AI”转换成可定位的阅读问题，再做最小必要修改。保留用户要求的体裁、声音、人物选择、事件结果和前后文接口。

## 工作方式

1. 读取待改段落与必要上下文。找出用户要求保留的事实；上下文不足时，不替人物新增经历、信息和动机。
2. 先检查因果、视角人物所知、指代及动作的字面可行性，再检查语言。
3. 根据实际症状读取 [叙事技巧](references/techniques.md)，只处理有证据的问题。
4. 按 [改稿与验收](references/revision.md) 冻结正常区域、修改必要范围、连读前后接口。
5. 用户要成稿时优先交付改稿；要求诊断时说明原句问题、修改理由与影响。不宣称完成未做的检测。

## 编辑边界

- 不把短段、高频词、长句或漂亮意象单独判为错误。
- 不用错字、乱码、零宽字符、随机口癖、病句和无因遗漏制造自然感。
- 不把所有句子压缩成电报体，不把人物都改成同一种简短声口。
- 不把规则写进正文，也不要求每场景具备固定数量的动作、心理或感官细节。
- 只改文风时，不改剧情结果、关系阶段、数字和人物知识；确需改动事实时单独说明。
- 不自动将正文提交外部检测服务；用户提供的分数只作为待查线索。

## 辅助统计

用户点名重复段首、连续短段或模板词时，可运行：

```bash
python scripts/audit_prose_patterns.py 原稿.txt 改稿.txt --json
```

该命令从本技能目录运行；也可使用脚本绝对路径。脚本只读文件、不联网，仅报告模式。使用相同格式的纯正文对比，结合相邻好段落与人工连读，不把指标当作合格线。
