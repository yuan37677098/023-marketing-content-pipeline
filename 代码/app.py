import gradio as gr
import json
from database import init_db, load_products, get_run_history, get_run_stats
from workflow import WorkflowEngine

init_db()
engine = WorkflowEngine()
products = load_products()

PRODUCT_CHOICES = [f"{p['name']}（{p['category']}）" for p in products]
PRODUCT_MAP = {f"{p['name']}（{p['category']}）": p for p in products}


def run_workflow(product_choice, custom_name, custom_desc, custom_points, custom_audience, custom_price, custom_category):
    """执行完整工作流"""
    if product_choice == "自定义产品":
        if not custom_name or not custom_desc:
            yield "❌ 请填写产品名称和描述", None, None, None, None, None, None, None, None
            return
        product = {
            "name": custom_name,
            "description": custom_desc,
            "selling_points": [s.strip() for s in custom_points.split(",") if s.strip()] if custom_points else ["暂无"],
            "target_audience": custom_audience or "通用消费者",
            "price": custom_price or "待定",
            "category": custom_category or "其他"
        }
    else:
        product = PRODUCT_MAP[product_choice]

    yield "⏳ 正在执行工作流...", None, None, None, None, None, None, None, None

    result = engine.execute(product)

    if not result["success"]:
        error_msg = "\n".join(result.get("errors", ["未知错误"]))
        yield f"❌ 工作流执行失败：\n{error_msg}", None, None, None, None, None, None, None, None
        return

    # 构建日志
    log_lines = [f"{'步骤':<10} {'状态':<6} {'耗时':<8} {'Tokens':<8} 概要"]
    log_lines.append("-" * 60)
    for log in result["logs"]:
        status_icon = "✅" if log["status"] == "success" else "❌"
        log_lines.append(
            f"{log['step']:<10} {status_icon:<6} {log['duration']}s{'':<4} {log['tokens']:<8} {log.get('summary', '')}"
        )
    log_lines.append("-" * 60)
    log_lines.append(f"总耗时：{result['total_duration']}s | 总Tokens：{result['total_tokens']}")

    # 获取文案文本
    cw = result["copywriting"]
    strategy_text = json.dumps(result["strategy"], ensure_ascii=False, indent=2)

    wechat_text = _format_copy(cw.get("wechat", {}), "微信推文")
    xhs_text = _format_copy(cw.get("xiaohongshu", {}), "小红书笔记")
    douyin_text = _format_copy(cw.get("douyin", {}), "抖音脚本")

    # 获取渲染模板
    rendered = result.get("rendered", {})
    wechat_html = rendered.get("wechat", "<p>生成失败</p>")
    xhs_html = rendered.get("xiaohongshu", "<p>生成失败</p>")
    douyin_html = rendered.get("douyin", "<p>生成失败</p>")

    yield (
        "\n".join(log_lines),
        "\n".join(log_lines),
        strategy_text,
        wechat_text,
        xhs_text,
        douyin_text,
        wechat_html,
        xhs_html,
        douyin_html,
    )


def _format_copy(content: dict, platform: str) -> str:
    if "error" in content:
        return f"❌ {platform}生成失败：{content['error']}"
    lines = [f"【{platform}】"]
    if "title" in content:
        lines.append(f"标题：{content['title']}")
    if "body" in content:
        lines.append(f"\n{content['body']}")
    if "tags" in content:
        lines.append(f"\n标签：{content['tags']}")
    if "cta" in content:
        lines.append(f"CTA：{content['cta']}")
    if "hook" in content:
        lines.insert(1, f"Hook：{content['hook']}")
    if "visual_tips" in content:
        lines.append(f"画面：{content['visual_tips']}")
    if "bgm_style" in content:
        lines.append(f"BGM：{content['bgm_style']}")
    return "\n".join(lines)


def load_stats():
    stats = get_run_stats()
    history = get_run_history(5)
    lines = [
        f"📊 运行统计",
        f"总运行次数：{stats['total_runs']}",
        f"成功次数：{stats['success_runs']}",
        f"平均耗时：{round(stats['avg_duration'] or 0, 1)}s",
        f"平均Tokens：{round(stats['avg_tokens'] or 0)}",
        f"\n最近5次运行："
    ]
    for h in history:
        icon = "✅" if h["status"] == "success" else "❌"
        lines.append(f"  {icon} #{h['id']} {h['product_name']} — {round(h['total_duration'] or 0, 1)}s")
    return "\n".join(lines)


def toggle_custom(choice):
    return gr.update(visible=(choice == "自定义产品"))


with gr.Blocks(title="AI营销内容生产线") as app:
    gr.Markdown("# AI营销内容生产线")
    gr.Markdown("输入产品信息 → 自动编排策略 → 并行生成三平台文案 → 模板预览 → 一键输出")

    with gr.Row():
        with gr.Column(scale=1):
            gr.Markdown("### 📦 产品信息输入")
            product_choice = gr.Dropdown(
                choices=PRODUCT_CHOICES + ["自定义产品"],
                label="选择产品",
                value=PRODUCT_CHOICES[0]
            )

            with gr.Group(visible=False) as custom_group:
                custom_name = gr.Textbox(label="产品名称", placeholder="如：星环智能手表 Pro")
                custom_desc = gr.Textbox(label="产品描述", placeholder="一句话描述产品", lines=2)
                custom_points = gr.Textbox(label="核心卖点（逗号分隔）", placeholder="续航14天, 血氧监测, 防水")
                custom_audience = gr.Textbox(label="目标人群", placeholder="注重健康的都市白领")
                custom_price = gr.Textbox(label="价格", placeholder="899-1299元")
                custom_category = gr.Textbox(label="品类", placeholder="科技数码")

            product_choice.change(toggle_custom, [product_choice], [custom_group])

            run_btn = gr.Button("🚀 开始生产", variant="primary", size="lg")
            status_text = gr.Textbox(label="执行状态", lines=2)

        with gr.Column(scale=2):
            gr.Markdown("### 📋 执行日志")
            log_output = gr.Textbox(label="", lines=8)

    with gr.Row():
        with gr.Column():
            gr.Markdown("### 🎯 营销策略")
            strategy_output = gr.Textbox(label="", lines=12)

        with gr.Column():
            gr.Markdown("### 📊 运行统计")
            stats_output = gr.Textbox(label="", lines=12, value=load_stats())
            refresh_btn = gr.Button("🔄 刷新统计")
            refresh_btn.click(load_stats, outputs=[stats_output])

    gr.Markdown("### 📝 生成文案")
    with gr.Row():
        wechat_text = gr.Textbox(label="微信推文", lines=15)
        xhs_text = gr.Textbox(label="小红书笔记", lines=15)
        douyin_text = gr.Textbox(label="抖音脚本", lines=15)

    gr.Markdown("### 🎨 模板预览")
    with gr.Row():
        wechat_html = gr.HTML(label="微信")
        xhs_html = gr.HTML(label="小红书")
        douyin_html = gr.HTML(label="抖音")

    run_btn.click(
        run_workflow,
        inputs=[product_choice, custom_name, custom_desc, custom_points,
                custom_audience, custom_price, custom_category],
        outputs=[status_text, log_output, strategy_output,
                 wechat_text, xhs_text, douyin_text,
                 wechat_html, xhs_html, douyin_html]
    )

if __name__ == "__main__":
    app.launch(server_name="0.0.0.0", server_port=7860)
