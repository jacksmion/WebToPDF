# export_master.py (智能适配版)

import argparse
import asyncio
import re
import sys
import os
from playwright.async_api import async_playwright, Error


def sanitize_filename(title: str) -> str:
    sanitized_title = re.sub(r'[\\/*?:"<>|]', "", title)
    sanitized_title = re.sub(r'\s+', ' ', sanitized_title).strip()
    return sanitized_title[:200]

async def export_url_to_pdf(url: str):
    try:
        async with async_playwright() as p:
            print("▶️  正在启动浏览器...")
            browser = await p.chromium.launch()
            
            # ==================================================================
            #  核心逻辑：根据URL类型，执行不同的策略
            # ==================================================================
            if 'mp.weixin.qq.com' in url:
                # --- 微信公众号专用策略 ---
                print("微信公众号文章 detected，正在应用专用策略...")

                context = await browser.new_context(
                    **p.devices["iPhone 13 Pro"]
                )
                page = await context.new_page()

                print(f"🌍 正在以登录状态导航至: {url}")
                await page.goto(url, wait_until="domcontentloaded", timeout=60000)

                print("🖼️  正在强制加载所有微信图片...")
                image_selector = 'img[data-src*="http"]'
                count = await page.locator(image_selector).count()
                print(f"   共找到 {count} 张微信图片。")

                # --- 核心逻辑修改：在循环内部重新定位元素 ---
                for i in range(count):
                    try:
                        print(f"   - 正在处理第 {i + 1}/{count} 张图片...")
                        # 关键：每次循环都重新获取定位器，确保它引用的是当前DOM中的元素
                        img = page.locator(image_selector).nth(i)
                        
                        # 等待元素附加到DOM上，以防万一
                        await img.wait_for(state='attached', timeout=5000)

                        # 强制将图片滚动到视野中
                        await img.scroll_into_view_if_needed(timeout=10000)
                        
                        # 等待一小段时间让JS开始加载图片并等待网络平静
                        await page.wait_for_timeout(200) # 短暂等待JS响应
                        await page.wait_for_load_state('networkidle', timeout=5000)

                    except Error as e:
                        # 如果某个图片处理失败（例如文章末尾的广告图片被移除），记录并继续
                        print(f"   ⚠️  处理第 {i + 1} 张图片时发生错误，继续... Error: {e}")

                print("✅ 所有图片已尝试加载完毕。")
                
                print("📰 正在获取微信文章标题...")
                title_element = page.locator("#activity-name")
                await title_element.wait_for(timeout=5000)
                title = await title_element.inner_text()

            else:
                # --- 通用网站策略 ---
                print("通用网站 detected，正在应用标准策略...")
                
                context = await browser.new_context(
                    # 模拟桌面版Chrome，更具通用性
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
                    viewport={'width': 1920, 'height': 1080}
                )
                page = await context.new_page()

                print(f"🌍 正在导航至: {url}")
                await page.goto(url, wait_until="networkidle", timeout=60000)

                print("📜 正在智能滚动页面以加载动态内容...")
                last_height = 0
                while True:
                    await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                    await page.wait_for_timeout(1000)
                    new_height = await page.evaluate("document.body.scrollHeight")
                    if new_height == last_height:
                        break
                    last_height = new_height
                
                print("📰 正在获取通用网页标题...")
                title = await page.title()

            # ==================================================================
            #  通用导出逻辑
            # ==================================================================
            if not title:
                print("⚠️  无法获取网页标题，将使用默认文件名。")
                title = "exported_page"

            filename = sanitize_filename(title) + ".pdf"

            print(f"📄 正在将页面导出为PDF: '{filename}'")
            await page.evaluate("window.scrollTo(0, 0)")
            await page.wait_for_timeout(1000)
            
            await page.pdf(
                path=filename,
                format="A4",
                print_background=True,
                margin={"top": "1cm", "bottom": "1cm", "left": "1cm", "right": "1cm"}
            )

            await context.close()
            await browser.close()
            print(f"✅ 成功导出！文件已保存为: {filename}")

    except Error as e:
        print(f"❌ 发生错误: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"❌ 发生未知错误: {e}", file=sys.stderr)
        sys.exit(1)

async def main():
    parser = argparse.ArgumentParser(description="一个智能适配的网页到PDF导出工具 (支持微信公众号)。")
    parser.add_argument("url", help="需要导出的网页URL。")
    args = parser.parse_args()
    await export_url_to_pdf(args.url)

if __name__ == "__main__":
    asyncio.run(main())