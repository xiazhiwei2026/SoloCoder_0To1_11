import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse

test_urls = [
    "https://www.baidu.com",
    "https://news.qq.com",
]

headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
}

for url in test_urls:
    print("=" * 70)
    print(f"Testing URL: {url}")
    print("=" * 70)
    
    try:
        print(f"\n[1] 发送网络请求...")
        response = requests.get(url, headers=headers, timeout=15)
        print(f"    状态码: {response.status_code}")
        print(f"    内容长度: {len(response.text)} 字符")
        
        if len(response.text) < 100:
            print("    [WARNING] 内容太短，可能被反爬")
            continue
        
        print(f"\n[2] 解析HTML...")
        soup = BeautifulSoup(response.text, 'lxml')
        
        print(f"\n[3] 检查 soup.body 是否存在...")
        if soup.body:
            print("    soup.body 存在")
        else:
            print("    [ERROR] soup.body 不存在")
            continue
        
        print(f"\n[4] 直接从 soup.body 提取所有文本...")
        all_text = soup.body.get_text()
        print(f"    原始文本长度: {len(all_text)}")
        
        lines = []
        for line in all_text.split('\n'):
            stripped = line.strip()
            if stripped:
                lines.append(stripped)
        cleaned_text = '\n'.join(lines)
        print(f"    清理后文本长度: {len(cleaned_text)}")
        if len(cleaned_text) > 0:
            print(f"    前200字符:\n{cleaned_text[:200]}")
        else:
            print("    [ERROR] 没有提取到任何文本！")
        
        print(f"\n[5] 查找所有 img 标签...")
        all_imgs = soup.find_all('img')
        print(f"    找到 {len(all_imgs)} 个 img 标签")
        
        for i, img in enumerate(all_imgs[:5]):
            print(f"\n    图片 {i+1}:")
            for attr in ['src', 'data-src', 'data-original', 'data-url']:
                val = img.get(attr)
                if val:
                    print(f"      {attr}: {str(val)[:100]}")
        
        print(f"\n[6] 尝试解析第一个有效图片URL...")
        first_valid_img = None
        for img in all_imgs:
            for attr in ['src', 'data-src', 'data-original', 'data-url']:
                val = img.get(attr)
                if val and isinstance(val, str) and val.strip():
                    img_url = val.strip()
                    
                    if img_url.startswith('//'):
                        img_url = 'https:' + img_url
                    elif img_url.startswith('/'):
                        img_url = urljoin(url, img_url)
                    elif not img_url.startswith(('http://', 'https://')):
                        img_url = urljoin(url, img_url)
                    
                    parsed = urlparse(img_url)
                    if parsed.scheme in ['http', 'https'] and parsed.netloc:
                        first_valid_img = img_url
                        print(f"    找到有效图片URL: {first_valid_img}")
                        break
            if first_valid_img:
                break
        
        if not first_valid_img:
            print("    [WARNING] 没有找到有效的图片URL")
        
        print(f"\n[7] 检查 _find_main_content 逻辑...")
        selectors = [
            'article', '[class*="article"]', '[class*="content"]',
            '[class*="post"]', '[class*="entry"]', '[id*="article"]',
            '[id*="content"]', '[id*="post"]', 'main', '[role="main"]', 'body'
        ]
        
        candidates = []
        for selector in selectors:
            elements = soup.select(selector)
            for elem in elements:
                if elem.name in ['script', 'style']:
                    continue
                text_length = len(elem.get_text(strip=True))
                if text_length > 20:
                    candidates.append((text_length, selector, elem.name))
                    print(f"    选择器 [{selector}] 找到元素，文本长度: {text_length}")
        
        if candidates:
            candidates.sort(key=lambda x: x[0], reverse=True)
            print(f"\n    选择的元素: {candidates[0][1]} (长度: {candidates[0][0]})")
        else:
            print("    [WARNING] 没有找到符合条件的元素")
        
    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()
    
    print("\n")
