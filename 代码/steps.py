import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from llm_client import call_llm
from templates import render_wechat, render_xiaohongshu, render_douyin

STRATEGY_SYSTEM = """你是一位资深营销策划，擅长根据产品信息制定多平台营销策略。
你需要分析产品特点，输出一份结构化的营销策略方案。

输出JSON格式：
{
  "recommended_channels": ["渠道1", "渠道2"],
  "channel_reasons": {"渠道1": "理由", "渠道2": "理由"},
  "content_direction": "内容总方向（一句话）",
  "selling_points_priority": ["卖点1（最重要）", "卖点2", "卖点3"],
  "tone": "语气建议（如：轻松活泼/专业理性/温暖走心）",
  "keywords": ["关键词1", "关键词2", "关键词3"],
  "hashtags": ["#标签1", "#标签2", "#标签3"]
}

只输出JSON，不要输出其他内容。"""

STRATEGY_USER = """请为以下产品制定营销策略：

产品名称：{name}
产品描述：{description}
核心卖点：{selling_points}
目标人群：{target_audience}
价格：{price}
品类：{category}"""

PLATFORM_CONFIGS = {
    "wechat": {
        "name": "微信推文",
        "system": """你是一位微信公众号资深写手。根据给定的产品信息和营销策略，撰写一篇微信公众号推文。

要求：
- 标题吸引眼球，可用数字、疑问句、对比等技巧
- 正文1000-1500字
- 结构清晰：开头引入→痛点共鸣→产品介绍→卖点展开→用户证言→CTA
- 语气符合策略建议
- 自然融入关键词

输出JSON格式：
{
  "title": "推文标题",
  "body": "正文内容（用\\n\\n分段）",
  "keywords": ["关键词1", "关键词2"],
  "cta": "行动号召文案"
}

只输出JSON。""",
        "prompt_template": "产品信息：{product}\n\n营销策略：{strategy}\n\n请撰写微信公众号推文。"
    },
    "xiaohongshu": {
        "name": "小红书笔记",
        "system": """你是一位小红书爆款笔记写手。根据给定的产品信息和营销策略，撰写一篇小红书笔记。

要求：
- 标题要有"标题党"感，加emoji，用数字或"必入""绝绝子"等口语
- 正文500-800字
- 口语化、亲切、有代入感
- 大量使用emoji表情
- 分点说明，每点简短有力
- 结尾加互动引导（点赞收藏关注）
- 标签3-5个

输出JSON格式：
{
  "title": "笔记标题（含emoji）",
  "body": "正文内容（含emoji，用\\n\\n分段）",
  "tags": "#标签1 #标签2 #标签3",
  "cta": "互动引导文案"
}

只输出JSON。""",
        "prompt_template": "产品信息：{product}\n\n营销策略：{strategy}\n\n请撰写小红书笔记。"
    },
    "douyin": {
        "name": "抖音脚本",
        "system": """你是一位抖音短视频脚本写手。根据给定的产品信息和营销策略，撰写一个30-60秒的短视频口播脚本。

要求：
- 前3秒要有强hook（制造悬念/反常识/痛点直击）
- 口语化、节奏快、信息密度高
- 总时长控制在30-60秒（约90-180字）
- 结构：Hook → 痛点 → 产品介绍 → 卖点（2-3个） → CTA
- 标注画面建议和BGM风格

输出JSON格式：
{
  "title": "视频标题",
  "hook": "前3秒hook文案",
  "body": "口播正文",
  "visual_tips": "画面建议",
  "bgm_style": "BGM风格建议",
  "cta": "结尾行动号召",
  "tags": "#标签1 #标签2 #标签3"
}

只输出JSON。""",
        "prompt_template": "产品信息：{product}\n\n营销策略：{strategy}\n\n请撰写抖音短视频口播脚本。"
    }
}


def parse_json_safely(text: str) -> dict:
    """从LLM输出中提取JSON，处理markdown代码块包裹"""
    text = text.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        lines = [l for l in lines if not l.strip().startswith("```")]
        text = "\n".join(lines)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}") + 1
        if start >= 0 and end > start:
            return json.loads(text[start:end])
        return {"raw": text}


def step_parse_input(product: dict) -> dict:
    """步骤1：解析产品输入"""
    start = time.time()
    parsed = {
        "name": product["name"],
        "description": product["description"],
        "selling_points": ", ".join(product["selling_points"]),
        "target_audience": product["target_audience"],
        "price": product["price"],
        "category": product["category"]
    }
    return {
        "result": parsed,
        "duration": round(time.time() - start, 2),
        "tokens": 0,
        "summary": f"解析产品：{parsed['name']}"
    }


def step_generate_strategy(product_info: dict) -> dict:
    """步骤2：AI生成营销策略"""
    user_prompt = STRATEGY_USER.format(**product_info)
    llm_result = call_llm(STRATEGY_SYSTEM, user_prompt, temperature=0.7)
    strategy = parse_json_safely(llm_result["content"])

    return {
        "result": strategy,
        "duration": llm_result["duration"],
        "tokens": llm_result["tokens"],
        "summary": f"策略方向：{strategy.get('content_direction', 'N/A')}"
    }


def _generate_one_platform(platform: str, product_str: str, strategy_str: str) -> dict:
    """为单个平台生成文案（供并行调用）"""
    config = PLATFORM_CONFIGS[platform]
    user_prompt = config["prompt_template"].format(product=product_str, strategy=strategy_str)
    llm_result = call_llm(config["system"], user_prompt, temperature=0.8)
    content = parse_json_safely(llm_result["content"])

    return {
        "platform": platform,
        "result": content,
        "duration": llm_result["duration"],
        "tokens": llm_result["tokens"],
        "summary": f"{config['name']}：{content.get('title', '生成失败')}"
    }


def step_generate_copywriting(product_info: dict, strategy: dict) -> dict:
    """步骤3：并行生成三个平台文案"""
    product_str = json.dumps(product_info, ensure_ascii=False)
    strategy_str = json.dumps(strategy, ensure_ascii=False)

    results = {}
    total_tokens = 0
    total_duration = 0
    start = time.time()

    with ThreadPoolExecutor(max_workers=3) as executor:
        futures = {}
        for platform in ["wechat", "xiaohongshu", "douyin"]:
            future = executor.submit(_generate_one_platform, platform, product_str, strategy_str)
            futures[future] = platform

        for future in as_completed(futures):
            try:
                r = future.result()
                results[r["platform"]] = r["result"]
                total_tokens += r["tokens"]
            except Exception as e:
                platform = futures[future]
                results[platform] = {"error": str(e)}

    total_duration = round(time.time() - start, 2)

    return {
        "result": results,
        "duration": total_duration,
        "tokens": total_tokens,
        "summary": f"生成 {len(results)} 个平台文案（并行耗时{total_duration}s）"
    }


def step_render_templates(copywriting: dict) -> dict:
    """步骤4：模板渲染"""
    start = time.time()

    rendered = {}
    render_map = {
        "wechat": render_wechat,
        "xiaohongshu": render_xiaohongshu,
        "douyin": render_douyin,
    }

    for platform, content in copywriting.items():
        if "error" not in content:
            rendered[platform] = render_map[platform](content)
        else:
            rendered[platform] = f'<div style="color:red;padding:20px;">生成失败：{content["error"]}</div>'

    return {
        "result": rendered,
        "duration": round(time.time() - start, 2),
        "tokens": 0,
        "summary": f"渲染 {len(rendered)} 个模板"
    }


def step_export(copywriting: dict) -> dict:
    """步骤5：导出输出（纯展示，无额外处理）"""
    platforms = [p for p in copywriting if "error" not in copywriting[p]]
    return {
        "result": copywriting,
        "duration": 0,
        "tokens": 0,
        "summary": f"导出 {len(platforms)} 个平台内容"
    }
