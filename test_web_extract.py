import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import re

test_urls = [
    "https://www.baidu.com",
    "https://news.sina.com.cn",
]

headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
}

for url in test_urls:
    print("=" * 60)
    print(f"Testing URL: {url}")
    print("=" * 60)
    
    try:
        response = requests.get(url, headers=headers, timeout=10)
        response.encoding = response.apparent_encoding
        html = response.text
        print(f"[OK] 成功获取网页，长度: {len(html)}")
        
        soup = BeautifulSoup(html, 'lxml')
        print(f"[OK] 成功解析HTML")
        
        print("\n--- 1. 检查 body 文本 ---")
        if soup.body:
            body_text = soup.body.get_text(strip=True)
            print(f"body 文本长度: {len(body_text)}")
            print(f"前500字符: {body_text[:500] if body_text else '空'}")
        else:
            print("[WARNING] 没有找到 body 标签")
        
        print("\n--- 2. 检查删除导航等标签后的情况 ---")
        soup_copy = BeautifulSoup(html, 'lxml')
        for tag in soup_copy(['script', 'style', 'nav', 'footer', 'aside', 'header']):
            tag.decompose()
        
        if soup_copy.body:
            body_text_after = soup_copy.body.get_text(strip=True)
            print(f"删除后 body 文本长度: {len(body_text_after)}")
        
        print("\n--- 3. 查找正文区域 ---")
        selectors = [
            'article',
            '[class*="article"]',
            '[class*="content"]',
            '[class*="post"]',
            '[class*="entry"]',
            '[id*="article"]',
            '[id*="content"]',
            '[id*="post"]',
            'main',
            '[role="main"]'
        ]
        
        found_elem = None
        for selector in selectors:
            elements = soup_copy.select(selector)
            for elem in elements:
                text_length = len(elem.get_text(strip=True))
                print(f"选择器 [{selector}] 找到元素，文本长度: {text_length}")
                if text_length > 50:
                    found_elem = elem
                    print(f"  -> 选择此元素作为正文 (长度>50)")
                    break
            if found_elem:
                break
        
        if not found_elem:
            print("[WARNING] 没有找到符合条件的正文区域，将使用整个 body")
            found_elem = soup_copy.body
        
        if found_elem:
            print(f"\n--- 4. 从选中元素提取文本 ---")
            text = found_elem.get_text()
            lines = []
            for line in text.split('\n'):
                stripped = line.strip()
                if stripped:
                    lines.append(stripped)
            result = '\n'.join(lines)
            result = re.sub(r'\n{3,}', '\n\n', result)
            print(f"提取的文本长度: {len(result)}")
            print(f"前500字符:\n{result[:500] if result else '空'}")
        
        print("\n--- 5. 查找图片 ---")
        all_imgs = soup.find_all('img')
        print(f"页面共有 {len(all_imgs)} 个 img 标签")
        
        for i, img in enumerate(all_imgs[:10]):
            print(f"\n图片 {i+1}:")
            for attr in ['data-src', 'data-original', 'src']:
                val = img.get(attr)
                if val:
                    print(f"  {attr}: {val[:100] if len(str(val)) > 100 else val}")
        
    except Exception as e:
        print(f"[ERROR] {e}")
        import traceback
        traceback.print_exc()
    
    print("\n")
