# WebToPDF - Merged version with advanced features and optimizations
import argparse
import asyncio
import re
import sys
import os
from pathlib import Path
from urllib.parse import urlparse
from playwright.async_api import async_playwright, Error


def sanitize_filename(title: str) -> str:
    sanitized_title = re.sub(r'[\\/*?:\"<>|]', "", title)
    sanitized_title = re.sub(r'\s+', ' ', sanitized_title).strip()
    return sanitized_title[:200]


class WebToPDFConverter:
    def __init__(self, output_dir="output", headless=True, timeout=60000):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        self.headless = headless
        self.timeout = timeout
        self.browser = None
        self.is_browser_initialized = False

    async def initialize_browser(self):
        """Initialize browser once to be reused across multiple conversions."""
        if not self.is_browser_initialized:
            self.playwright = await async_playwright().start()
            self.browser = await self.playwright.chromium.launch(headless=self.headless)
            self.is_browser_initialized = True

    async def close_browser(self):
        """Close browser when done."""
        if self.is_browser_initialized and self.browser:
            await self.browser.close()
            await self.playwright.stop()
            self.is_browser_initialized = False

    async def process_wechat_article(self, page, url):
        """Process WeChat article specifically."""
        print("微信公众号文章 detected，正在应用专用策略...")

        # Set mobile context for WeChat articles
        await page.set_extra_http_headers({"Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8"})
        
        print(f"🌍 正在以登录状态导航至: {url}")
        await page.goto(url, wait_until="domcontentloaded", timeout=self.timeout)

        print("🖼️  正在强制加载所有微信图片...")
        image_selector = 'img[data-src*="http"]'
        count = await page.locator(image_selector).count()
        print(f"   共找到 {count} 张微信图片。")

        # Process images with better error handling
        for i in range(count):
            try:
                print(f"   - 正在处理第 {i + 1}/{count} 张图片...")
                img = page.locator(image_selector).nth(i)
                await img.wait_for(state='attached', timeout=5000)
                await img.scroll_into_view_if_needed(timeout=10000)
                await page.wait_for_timeout(200)
                await page.wait_for_load_state('networkidle', timeout=5000)
            except Exception as e:
                print(f"   ⚠️  处理第 {i + 1} 张图片时发生错误，继续... Error: {e}")

        print("✅ 所有图片已尝试加载完毕。")
        
        print("📰 正在获取微信文章标题...")
        title_element = page.locator("#activity-name")
        try:
            await title_element.wait_for(timeout=5000)
            title = await title_element.inner_text()
        except Exception:
            title = "WeChat_Article"
        
        return title

    async def process_general_website(self, page, url):
        """Process general websites."""
        print("通用网站 detected，正在应用标准策略...")
        
        print(f"🌍 正在导航至: {url}")
        await page.goto(url, wait_until="networkidle", timeout=self.timeout)

        print("📜 正在智能滚动页面以加载动态内容...")
        last_height = 0
        scroll_attempts = 0
        max_scroll_attempts = 5  # Prevent infinite scrolling
        
        while scroll_attempts < max_scroll_attempts:
            await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            await page.wait_for_timeout(1000)
            new_height = await page.evaluate("document.body.scrollHeight")
            if new_height == last_height:
                break
            last_height = new_height
            scroll_attempts += 1

        print("📰 正在获取通用网页标题...")
        title = await page.title()
        return title

    async def convert_url_to_pdf(self, url: str, semaphore: asyncio.Semaphore):
        """Convert a single URL to PDF with semaphore for concurrency control."""
        async with semaphore:  # Limit concurrent operations
            try:
                await self.initialize_browser()
                context = await self.browser.new_context(
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
                    viewport={'width': 1920, 'height': 1080}
                )
                page = await context.new_page()

                # Determine strategy based on URL
                if 'mp.weixin.qq.com' in url:
                    title = await self.process_wechat_article(page, url)
                else:
                    title = await self.process_general_website(page, url)

                # Sanitize and create filename
                if not title:
                    print("⚠️  无法获取网页标题，将使用默认文件名。")
                    title = "exported_page"
                
                filename = sanitize_filename(title) + ".pdf"
                filepath = self.output_dir / filename

                print(f"📄 正在将页面导出为PDF: '{filename}'")
                await page.evaluate("window.scrollTo(0, 0)")
                await page.wait_for_timeout(1000)
                
                await page.pdf(
                    path=str(filepath),
                    format="A4",
                    print_background=True,
                    margin={"top": "1cm", "bottom": "1cm", "left": "1cm", "right": "1cm"}
                )

                await context.close()
                print(f"✅ 成功导出！文件已保存为: {filepath}")
                return {"url": url, "success": True, "file": str(filepath)}
                
            except Exception as e:
                error_msg = f"❌ 处理URL时发生错误: {url}, Error: {e}"
                print(error_msg, file=sys.stderr)
                return {"url": url, "success": False, "error": str(e)}

    async def convert_multiple_urls(self, urls, max_concurrent=3):
        """Convert multiple URLs concurrently with limited concurrency."""
        semaphore = asyncio.Semaphore(max_concurrent)
        tasks = [self.convert_url_to_pdf(url, semaphore) for url in urls]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Process results and handle any exceptions
        success_count = 0
        for result in results:
            if isinstance(result, Exception):
                print(f"❌ 任务执行异常: {result}", file=sys.stderr)
            elif result and result["success"]:
                success_count += 1
                
        print(f"✅ 完成处理！成功转换 {success_count}/{len(urls)} 个URL")
        return results


async def main():
    parser = argparse.ArgumentParser(description="一个智能适配的网页到PDF导出工具 (支持微信公众号)。")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("-s", "--single", dest="single_url", help="单个URL。")
    group.add_argument("-f", "--file", dest="file_path", help="包含多个URL的文件路径（每行一个URL）。")
    parser.add_argument("--output-dir", default="output", help="输出目录 (默认: output)")
    parser.add_argument("--concurrency", type=int, default=3, help="并发处理数量 (默认: 3)")
    parser.add_argument("--timeout", type=int, default=60000, help="页面加载超时毫秒 (默认: 60000)")
    parser.add_argument("--headed", action="store_true", help="显示浏览器窗口 (默认: 无头模式)")

    args = parser.parse_args()

    converter = WebToPDFConverter(
        output_dir=args.output_dir,
        headless=not args.headed,
        timeout=args.timeout
    )

    try:
        if args.single_url:
            # Single URL processing
            semaphore = asyncio.Semaphore(1)  # Only one at a time for single processing
            result = await converter.convert_url_to_pdf(args.single_url, semaphore)
            if not result["success"]:
                sys.exit(1)
        else:
            # Multiple URL processing from file
            file_path = args.file_path
            if not os.path.exists(file_path):
                print(f"❌ 指定的文件不存在: {file_path}", file=sys.stderr)
                sys.exit(1)

            with open(file_path, "r", encoding="utf-8") as f:
                lines = [line.strip() for line in f.readlines()]

            urls = [line for line in lines if line and not line.startswith("#")]
            if not urls:
                print("⚠️  文件中未找到有效URL。", file=sys.stderr)
                sys.exit(1)

            print(f"▶️  找到 {len(urls)} 个有效URL")
            for url in urls:
                print(f"   - {url}")

            await converter.convert_multiple_urls(urls, max_concurrent=args.concurrency)

    except KeyboardInterrupt:
        print("\n⚠️  用户中断了操作", file=sys.stderr)
    except Exception as e:
        print(f"❌ 发生未知错误: {e}", file=sys.stderr)
        sys.exit(1)
    finally:
        await converter.close_browser()


if __name__ == "__main__":
    asyncio.run(main())