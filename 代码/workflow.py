"""工作流引擎 — Pipeline编排，管理多步骤顺序执行"""

import time
from database import create_run, update_run, log_step as db_log_step, save_content
from steps import (
    step_parse_input, step_generate_strategy,
    step_generate_copywriting, step_render_templates, step_export
)


class WorkflowEngine:
    steps = [
        {"name": "解析输入", "fn": None},
        {"name": "策略生成", "fn": "strategy"},
        {"name": "文案生成", "fn": "copywriting"},
        {"name": "模板渲染", "fn": "template"},
        {"name": "导出输出", "fn": "export"},
    ]

    def execute(self, product: dict) -> dict:
        """执行完整工作流，返回所有结果和日志"""
        run_id = create_run(product["name"])
        start_time = time.time()
        total_tokens = 0
        logs = []
        errors = []

        # 步骤1：解析输入
        r1 = step_parse_input(product)
        product_info = r1["result"]
        total_tokens += r1["tokens"]
        db_log_step(run_id, "解析输入", r1["summary"], "", r1["duration"], r1["tokens"])
        logs.append(self._make_log("解析输入", r1))

        # 步骤2：策略生成
        try:
            r2 = step_generate_strategy(product_info)
            strategy = r2["result"]
            total_tokens += r2["tokens"]
            db_log_step(run_id, "策略生成", product["name"], r2["summary"], r2["duration"], r2["tokens"])
            logs.append(self._make_log("策略生成", r2))
        except Exception as e:
            errors.append(f"策略生成失败：{e}")
            db_log_step(run_id, "策略生成", product["name"], str(e), 0, 0, "failed")
            logs.append({"step": "策略生成", "status": "failed", "error": str(e)})
            self._finalize(run_id, start_time, total_tokens, "failed")
            return {"success": False, "errors": errors, "logs": logs, "run_id": run_id}

        # 步骤3：文案生成（并行）
        try:
            r3 = step_generate_copywriting(product_info, strategy)
            copywriting = r3["result"]
            total_tokens += r3["tokens"]
            db_log_step(run_id, "文案生成", "三平台并行", r3["summary"], r3["duration"], r3["tokens"])
            logs.append(self._make_log("文案生成", r3))
        except Exception as e:
            errors.append(f"文案生成失败：{e}")
            db_log_step(run_id, "文案生成", "三平台并行", str(e), 0, 0, "failed")
            logs.append({"step": "文案生成", "status": "failed", "error": str(e)})
            self._finalize(run_id, start_time, total_tokens, "failed")
            return {"success": False, "errors": errors, "logs": logs, "run_id": run_id,
                    "strategy": strategy}

        # 保存文案到数据库
        for platform, content in copywriting.items():
            if "error" not in content:
                save_content(
                    run_id, platform,
                    content.get("title", ""),
                    content.get("body", ""),
                    content.get("tags", ""),
                    content.get("cta", "")
                )

        # 步骤4：模板渲染
        r4 = step_render_templates(copywriting)
        rendered = r4["result"]
        db_log_step(run_id, "模板渲染", str(len(rendered))+"个模板", r4["summary"], r4["duration"], r4["tokens"])
        logs.append(self._make_log("模板渲染", r4))

        # 步骤5：导出
        r5 = step_export(copywriting)
        db_log_step(run_id, "导出输出", "", r5["summary"], r5["duration"], r5["tokens"])
        logs.append(self._make_log("导出输出", r5))

        # 最终状态
        status = "success" if len(errors) == 0 else "partial"
        self._finalize(run_id, start_time, total_tokens, status)

        return {
            "success": True,
            "run_id": run_id,
            "product_info": product_info,
            "strategy": strategy,
            "copywriting": copywriting,
            "rendered": rendered,
            "logs": logs,
            "total_duration": round(time.time() - start_time, 2),
            "total_tokens": total_tokens,
            "errors": errors
        }

    def _make_log(self, step_name: str, result: dict) -> dict:
        return {
            "step": step_name,
            "status": "success",
            "duration": result["duration"],
            "tokens": result["tokens"],
            "summary": result["summary"]
        }

    def _finalize(self, run_id: int, start_time: float, tokens: int, status: str):
        duration = round(time.time() - start_time, 2)
        update_run(run_id, duration, tokens, status)
