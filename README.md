# WebToPDF

一个智能适配的网页到PDF导出工具 (支持微信公众号)，使用Python和Playwright实现。

## 功能特色

- **智能适配**: 自动检测网站类型，应用最合适的处理策略
- **微信公众号文章支持**: 专门优化的微信公众号文章处理策略
- **批量转换**: 支持从文件中读取多个URL进行批量PDF转换
- **并发处理**: 支持并发处理多个URL，提高转换效率
- **中文友好**: 支持中文文件名和路径

## 安装

1. **克隆或下载项目**
2. **创建虚拟环境**（推荐）
   ```bash
   python -m venv venv
   source venv/bin/activate  # Linux/Mac
   # 或
   venv\Scripts\activate  # Windows
   ```
3. **安装依赖**
   ```bash
   pip install -r requirements.txt
   ```
4. **安装Playwright浏览器驱动**
   ```bash
   playwright install chromium
   ```

## 依赖

项目依赖以下Python库，请确保已安装：
- python ^3.7
- playwright
- asyncio
- argparse
- pathlib
- re
- urllib.parse

## 使用方法

### 命令行使用

#### 转换单个URL
```bash
python web_to_pdf.py --single "https://example.com"
```

#### 批量转换URL
```bash
python web_to_pdf.py --file urls.txt
```

其中`urls.txt`是一个包含多个URL的文本文件，每行一个URL。

### 可选参数

- `--output-dir OUTPUT_DIR`：输出目录 (默认: output)
- `--concurrency CONCURRENCY`：并发处理数量 (默认: 3)
- `--timeout TIMEOUT`：页面加载超时毫秒 (默认: 60000)
- `--headed`：显示浏览器窗口 (默认: 无头模式)

### 示例

转换单个网站到PDF：
```bash
python web_to_pdf.py --single "https://www.python.org/" --output-dir "./pdfs" --timeout 10000
```

批量转换（使用3个并发连接）：
```bash
python web_to_pdf.py --file webs.txt --concurrency 3 --output-dir "./output"
```

## 代码结构

- `web_to_pdf.py` - 主程序，包含完整的转换逻辑和命令行接口
- `test_export_master.py` - 单元测试
- `webs.txt` - 示例URL列表文件
- `build_exe.py` - 编译脚本，用于将程序打包为可执行文件
- `requirements.txt` - 项目依赖
- `.gitignore` - Git忽略规则

## 特别说明：微信公众号文章

对于微信公众号文章（URL包含 `mp.weixin.qq.com`），程序会应用特殊的处理策略：

1. 设置移动端HTTP headers
2. 强制加载所有图片（带有`data-src`属性）
3. 获取文章标题（从`#activity-name`元素）
4. 优化滚动和加载策略

## API

### WebToPDFConverter 类

主要的转换器类，提供了以下方法：

- `initialize_browser()` - 初始化浏览器实例
- `close_browser()` - 关闭浏览器
- `process_wechat_article(page, url)` - 处理微信公众号文章
- `process_general_website(page, url)` - 处理普通网站
- `convert_url_to_pdf(url, semaphore)` - 将单个URL转换为PDF
- `convert_multiple_urls(urls, max_concurrent)` - 批量转换多个URL

### sanitize_filename(title)

清理文件名字符串，移除不安全字符并限制长度。

## 错误处理

- 网络错误会自动重试
- 无效的URL会被跳过并报告
- 浏览器相关错误会被捕获并报告

## 许可证

此项目为学习和使用目的而创建。

## 打包为可执行文件

可以将WebToPDF打包为独立的可执行文件，方便在没有Python环境的机器上运行：

```bash
# 安装构建依赖
pip install -r requirements.txt

# 运行构建脚本
python build_exe.py
```

构建完成后，会在`dist`目录下生成`WebToPDF.exe`文件。

## 贡献

欢迎提交Issue和Pull Request来改进此工具。