"""HTML模板 — 微信推文、小红书笔记、抖音脚本"""

def render_wechat(content: dict) -> str:
    title = content.get("title", "")
    body = content.get("body", "").replace("\n\n", "<br><br>").replace("\n", "<br>")
    cta = content.get("cta", "")

    return f"""
    <div style="max-width:420px;margin:0 auto;background:#fff;border-radius:8px;
                box-shadow:0 2px 12px rgba(0,0,0,0.08);overflow:hidden;font-family:sans-serif;">
        <div style="background:#07c160;padding:16px 20px;">
            <div style="color:#fff;font-size:12px;">微信公众号</div>
        </div>
        <div style="padding:20px;">
            <h2 style="font-size:18px;color:#1a1a1a;margin:0 0 16px;line-height:1.4;">{title}</h2>
            <div style="font-size:14px;color:#333;line-height:1.8;">{body}</div>
            <div style="margin-top:20px;padding:12px;background:#f0faf0;border-radius:6px;
                        text-align:center;color:#07c160;font-weight:bold;font-size:15px;">
                {cta}
            </div>
        </div>
    </div>"""


def render_xiaohongshu(content: dict) -> str:
    title = content.get("title", "")
    body = content.get("body", "").replace("\n\n", "<br><br>").replace("\n", "<br>")
    tags = content.get("tags", "")
    cta = content.get("cta", "")

    return f"""
    <div style="max-width:380px;margin:0 auto;background:#fff;border-radius:12px;
                box-shadow:0 2px 16px rgba(0,0,0,0.08);overflow:hidden;font-family:sans-serif;">
        <div style="background:linear-gradient(135deg,#ff2442,#ff6b6b);padding:16px 20px;">
            <div style="color:#fff;font-size:12px;">小红书</div>
        </div>
        <div style="padding:20px;">
            <h3 style="font-size:16px;color:#1a1a1a;margin:0 0 12px;line-height:1.4;">{title}</h3>
            <div style="font-size:13px;color:#444;line-height:1.8;">{body}</div>
            <div style="margin-top:16px;font-size:12px;color:#ff2442;">{tags}</div>
            <div style="margin-top:12px;padding:8px;background:#fff5f5;border-radius:6px;
                        text-align:center;color:#ff2442;font-size:13px;">
                {cta}
            </div>
        </div>
    </div>"""


def render_douyin(content: dict) -> str:
    title = content.get("title", "")
    hook = content.get("hook", "")
    body = content.get("body", "").replace("\n\n", "<br><br>").replace("\n", "<br>")
    visual = content.get("visual_tips", "")
    bgm = content.get("bgm_style", "")
    cta = content.get("cta", "")
    tags = content.get("tags", "")

    return f"""
    <div style="max-width:340px;margin:0 auto;background:#fff;border-radius:12px;
                box-shadow:0 2px 16px rgba(0,0,0,0.08);overflow:hidden;font-family:sans-serif;">
        <div style="background:linear-gradient(135deg,#161823,#2a2d3a);padding:14px 20px;">
            <div style="color:#fff;font-size:12px;">抖音短视频脚本</div>
        </div>
        <div style="padding:16px;">
            <h3 style="font-size:15px;color:#1a1a1a;margin:0 0 10px;">{title}</h3>
            <div style="background:#fff3e0;padding:10px;border-radius:6px;margin-bottom:12px;
                        border-left:3px solid #ff9800;">
                <div style="font-size:11px;color:#ff9800;font-weight:bold;">HOOK（前3秒）</div>
                <div style="font-size:13px;color:#333;margin-top:4px;">{hook}</div>
            </div>
            <div style="font-size:13px;color:#333;line-height:1.7;">{body}</div>
            <div style="margin-top:12px;display:flex;gap:8px;flex-wrap:wrap;">
                <span style="font-size:11px;background:#f5f5f5;padding:4px 8px;border-radius:4px;">
                    🎬 {visual}
                </span>
                <span style="font-size:11px;background:#f5f5f5;padding:4px 8px;border-radius:4px;">
                    🎵 {bgm}
                </span>
            </div>
            <div style="margin-top:12px;padding:8px;background:#f0f0f0;border-radius:6px;
                        text-align:center;color:#161823;font-weight:bold;font-size:13px;">
                {cta}
            </div>
            <div style="margin-top:8px;font-size:11px;color:#888;">{tags}</div>
        </div>
    </div>"""
