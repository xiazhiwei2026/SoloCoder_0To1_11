import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, Toplevel
from PIL import Image, ImageTk
import json
import os
import io
import re
from urllib.parse import urljoin, urlparse
import requests
from bs4 import BeautifulSoup

try:
    from PIL.Image import Resampling
    RESAMPLE_LANCZOS = Resampling.LANCZOS
except ImportError:
    RESAMPLE_LANCZOS = Image.LANCZOS


class ImageEditor:
    def __init__(self, root):
        self.root = root
        self.root.title("图文编辑工具")
        self.root.geometry("900x700")
        
        self.current_image_path = ""
        self.current_json_path = ""
        self.records = []
        self.current_index = -1
        
        self._create_ui()
    
    def _create_ui(self):
        url_frame = tk.Frame(self.root)
        url_frame.pack(pady=10, padx=10, fill=tk.X)
        
        tk.Label(url_frame, text="网页URL:").pack(side=tk.LEFT)
        
        self.entry_url = tk.Entry(url_frame, width=60)
        self.entry_url.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        
        self.btn_extract_url = tk.Button(url_frame, text="提取图文", command=self.extract_from_url)
        self.btn_extract_url.pack(side=tk.LEFT, padx=5)
        
        button_frame = tk.Frame(self.root)
        button_frame.pack(pady=5)
        
        self.btn_load_image = tk.Button(button_frame, text="载入图像", command=self.load_image)
        self.btn_load_image.pack(side=tk.LEFT, padx=5)
        
        self.btn_load_json = tk.Button(button_frame, text="载入图文记录", command=self.load_json)
        self.btn_load_json.pack(side=tk.LEFT, padx=5)
        
        self.btn_save_json = tk.Button(button_frame, text="保存图文记录", command=self.save_json)
        self.btn_save_json.pack(side=tk.LEFT, padx=5)
        
        nav_frame = tk.Frame(self.root)
        nav_frame.pack(pady=5)
        
        self.btn_prev = tk.Button(nav_frame, text="上一条", command=self.prev_record, state=tk.DISABLED)
        self.btn_prev.pack(side=tk.LEFT, padx=5)
        
        self.lbl_status = tk.Label(nav_frame, text="当前: 0/0")
        self.lbl_status.pack(side=tk.LEFT, padx=10)
        
        self.btn_next = tk.Button(nav_frame, text="下一条", command=self.next_record, state=tk.DISABLED)
        self.btn_next.pack(side=tk.LEFT, padx=5)
        
        main_frame = tk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        left_frame = tk.Frame(main_frame)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        tk.Label(left_frame, text="图像显示区").pack()
        self.image_frame = tk.Frame(left_frame, bg="gray", width=400, height=400)
        self.image_frame.pack(fill=tk.BOTH, expand=True)
        self.image_frame.pack_propagate(False)
        
        self.lbl_image = tk.Label(self.image_frame, text="暂无图像", bg="gray")
        self.lbl_image.place(relx=0.5, rely=0.5, anchor=tk.CENTER)
        
        right_frame = tk.Frame(main_frame)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(10, 0))
        
        tk.Label(right_frame, text="内容编辑区").pack()
        self.txt_content = scrolledtext.ScrolledText(right_frame, width=40, height=20)
        self.txt_content.pack(fill=tk.BOTH, expand=True)
        
        self.lbl_path = tk.Label(self.root, text="当前图像路径: 无", anchor=tk.W)
        self.lbl_path.pack(fill=tk.X, padx=10, pady=5)
    
    def load_image(self):
        file_path = filedialog.askopenfilename(
            title="选择图像文件",
            filetypes=[("图像文件", "*.png;*.jpg;*.jpeg;*.bmp;*.gif"), ("所有文件", "*.*")]
        )
        if file_path:
            self.current_image_path = file_path
            self._display_image(file_path)
            self.lbl_path.config(text=f"当前图像路径: {file_path}")
    
    def _display_image(self, image_source):
        try:
            if isinstance(image_source, Image.Image):
                img = image_source
            else:
                img = Image.open(image_source)
            
            frame_width = self.image_frame.winfo_width()
            frame_height = self.image_frame.winfo_height()
            
            if frame_width < 10 or frame_height < 10:
                frame_width, frame_height = 400, 400
            
            img_ratio = img.width / img.height
            frame_ratio = frame_width / frame_height
            
            if img_ratio > frame_ratio:
                new_width = frame_width - 20
                new_height = int(new_width / img_ratio)
            else:
                new_height = frame_height - 20
                new_width = int(new_height * img_ratio)
            
            img = img.resize((new_width, new_height), RESAMPLE_LANCZOS)
            self.photo = ImageTk.PhotoImage(img)
            
            self.lbl_image.config(image=self.photo, text="")
            self.lbl_image.place(relx=0.5, rely=0.5, anchor=tk.CENTER)
            return True
        except Exception as e:
            self.lbl_image.config(image="", text=f"无法加载图像\n{e}")
            messagebox.showerror("错误", f"无法加载图像: {e}")
            return False
    
    def extract_from_url(self):
        url = self.entry_url.get().strip()
        if not url:
            messagebox.showwarning("警告", "请输入网页URL")
            return
        
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
            self.entry_url.delete(0, tk.END)
            self.entry_url.insert(0, url)
        
        debug_window = Toplevel(self.root)
        debug_window.title("提取过程 - 调试信息")
        debug_window.geometry("800x600")
        
        debug_text = scrolledtext.ScrolledText(debug_window, wrap=tk.WORD)
        debug_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        def debug_log(msg):
            debug_text.insert(tk.END, msg + "\n")
            debug_text.see(tk.END)
            debug_window.update()
        
        self.btn_extract_url.config(state=tk.DISABLED, text="提取中...")
        self.root.update()
        
        try:
            debug_log("=" * 60)
            debug_log(f"开始提取网页: {url}")
            debug_log("=" * 60)
            
            debug_log("\n[1] 发送网络请求...")
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            }
            
            response = requests.get(url, headers=headers, timeout=30)
            debug_log(f"    状态码: {response.status_code}")
            
            if response.status_code != 200:
                debug_log(f"    [错误] 请求失败，状态码: {response.status_code}")
                messagebox.showerror("错误", f"网络请求失败，状态码: {response.status_code}")
                return
            
            response.encoding = response.apparent_encoding
            html = response.text
            debug_log(f"    HTML长度: {len(html)} 字符")
            
            if len(html) < 200:
                debug_log(f"    [警告] HTML内容太短，可能被反爬！")
                debug_log(f"    内容: {html[:500]}")
            
            debug_log("\n[2] 解析HTML...")
            soup = BeautifulSoup(html, 'html.parser')
            debug_log("    HTML解析成功")
            
            debug_log("\n[3] 删除无用标签 (script, style, noscript)...")
            for tag_name in ['script', 'style', 'noscript']:
                tags = soup.find_all(tag_name)
                if tags:
                    debug_log(f"    删除 {len(tags)} 个 {tag_name} 标签")
                for tag in tags:
                    tag.decompose()
            
            debug_log("\n[4] 提取正文文本...")
            text_content = ""
            
            if soup.body:
                debug_log("    使用 soup.body 提取文本")
                raw_text = soup.body.get_text(separator='\n', strip=True)
            else:
                debug_log("    soup.body 不存在，使用整个 soup 提取")
                raw_text = soup.get_text(separator='\n', strip=True)
            
            lines = []
            for line in raw_text.split('\n'):
                stripped = line.strip()
                if stripped and len(stripped) > 1:
                    lines.append(stripped)
            
            text_content = '\n\n'.join(lines)
            debug_log(f"    提取的文本长度: {len(text_content)} 字符")
            if len(text_content) > 0:
                debug_log(f"    前800字符:\n{text_content[:800]}")
            else:
                debug_log("    [警告] 未能提取到任何文本！")
            
            debug_log("\n[5] 查找图片...")
            first_image_url = None
            all_imgs = soup.find_all('img')
            debug_log(f"    找到 {len(all_imgs)} 个 img 标签")
            
            for i, img in enumerate(all_imgs[:15]):
                debug_log(f"\n    图片 {i+1}:")
                img_url = None
                
                for attr in ['data-src', 'data-original', 'data-url', 'src', 'data-lazy-src', 'data-srcset']:
                    val = img.get(attr)
                    if val:
                        debug_log(f"      {attr}: {str(val)[:120]}")
                        if not img_url and isinstance(val, str) and val.strip():
                            img_url = val.strip()
                
                if img_url and not first_image_url:
                    if img_url.startswith('//'):
                        img_url = 'https:' + img_url
                    elif img_url.startswith('/'):
                        img_url = urljoin(url, img_url)
                    elif not img_url.startswith(('http://', 'https://')):
                        img_url = urljoin(url, img_url)
                    
                    parsed = urlparse(img_url)
                    if parsed.scheme in ['http', 'https'] and parsed.netloc:
                        path_lower = parsed.path.lower()
                        if 'favicon' not in path_lower and 'logo' not in path_lower:
                            first_image_url = img_url
                            debug_log(f"\n    [选择] 使用此图片: {first_image_url}")
                            break
            
            debug_log("\n[6] 更新主界面...")
            
            debug_log("    清空文本编辑区...")
            self.txt_content.delete(1.0, tk.END)
            
            if text_content and len(text_content.strip()) > 0:
                debug_log("    插入提取的文本...")
                self.txt_content.insert(tk.END, text_content)
                debug_log(f"    文本已插入，编辑区内容长度: {len(self.txt_content.get(1.0, tk.END))}")
            else:
                debug_log("    插入默认提示文本...")
                self.txt_content.insert(tk.END, "未能提取到有效正文内容")
            
            image_loaded = False
            if first_image_url:
                debug_log(f"\n[7] 加载图片: {first_image_url}")
                
                try:
                    img_headers = {
                        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                        'Referer': '/'.join(first_image_url.split('/')[:3]),
                        'Accept': 'image/avif,image/webp,image/apng,image/*,*/*;q=0.8'
                    }
                    
                    img_response = requests.get(first_image_url, headers=img_headers, timeout=20)
                    debug_log(f"    图片响应状态码: {img_response.status_code}")
                    
                    img_data = img_response.content
                    debug_log(f"    图片数据大小: {len(img_data)} 字节")
                    
                    if len(img_data) < 200:
                        debug_log("    [错误] 图片数据太小")
                    else:
                        img = Image.open(io.BytesIO(img_data))
                        debug_log(f"    图片格式: {img.format}, 尺寸: {img.size}")
                        
                        if img.mode in ('RGBA', 'P', 'LA'):
                            img = img.convert('RGB')
                        elif img.mode != 'RGB':
                            img = img.convert('RGB')
                        
                        image_loaded = self._display_image(img)
                        if image_loaded:
                            debug_log("    图片显示成功")
                        else:
                            debug_log("    图片显示失败")
                except Exception as e:
                    debug_log(f"    [异常] 加载图片时出错: {e}")
                    import traceback
                    debug_log(traceback.format_exc())
                
                if image_loaded:
                    self.current_image_path = first_image_url
                    display_url = first_image_url[:80] + "..." if len(first_image_url) > 80 else first_image_url
                    self.lbl_path.config(text=f"当前图像URL: {display_url}")
                else:
                    self.lbl_image.config(image="", text=f"无法加载图片:\n{first_image_url[:50]}...")
                    self.current_image_path = first_image_url
                    self.lbl_path.config(text=f"当前图像URL: {first_image_url[:50]}")
            else:
                debug_log("    没有找到有效图片")
                self.lbl_image.config(image="", text="该网页无可用图片")
                self.current_image_path = ""
                self.lbl_path.config(text="当前图像URL: 无")
            
            debug_log("\n" + "=" * 60)
            debug_log("提取完成！")
            debug_log("=" * 60)
            debug_log(f"\n摘要:")
            debug_log(f"  - 文本长度: {len(text_content)} 字符")
            debug_log(f"  - 找到图片: {'是' if first_image_url else '否'}")
            debug_log(f"  - 图片加载: {'成功' if image_loaded else '失败/无'}")
            
            debug_log(f"\n[验证] 主界面状态:")
            debug_log(f"  - 编辑区内容长度: {len(self.txt_content.get(1.0, tk.END))}")
            debug_log(f"  - 当前图像路径: {self.current_image_path}")
            
            messagebox.showinfo("完成", 
                f"网页图文提取完成！\n"
                f"文本长度: {len(text_content)} 字符\n"
                f"找到图片: {'是' if first_image_url else '否'}\n"
                f"\n请查看调试窗口获取详细信息。")
            
        except requests.exceptions.RequestException as e:
            debug_log(f"\n[网络错误] {str(e)}")
            import traceback
            debug_log(traceback.format_exc())
            messagebox.showerror("错误", f"网络请求失败: {str(e)}\n\n请查看调试窗口获取详细信息。")
        except Exception as e:
            debug_log(f"\n[错误] {str(e)}")
            import traceback
            debug_log(traceback.format_exc())
            messagebox.showerror("错误", f"提取失败: {str(e)}\n\n请查看调试窗口获取详细信息。")
        finally:
            self.btn_extract_url.config(state=tk.NORMAL, text="提取图文")
    
    def _extract_clean_text(self, soup):
        if soup is None:
            return ""
        
        target = soup.body if soup.body else soup
        
        for br in target.find_all('br'):
            br.replace_with('\n')
        
        for p in target.find_all('p'):
            if p.get_text(strip=True):
                p.append('\n\n')
        
        for h in target.find_all(['h1', 'h2', 'h3', 'h4', 'h5', 'h6']):
            if h.get_text(strip=True):
                h.append('\n\n')
        
        for li in target.find_all('li'):
            if li.get_text(strip=True):
                li.append('\n')
        
        text = target.get_text()
        
        lines = []
        for line in text.split('\n'):
            stripped = line.strip()
            if stripped:
                lines.append(stripped)
        
        result = '\n'.join(lines)
        result = re.sub(r'\n{3,}', '\n\n', result)
        
        return result.strip()
    
    def _extract_first_image(self, soup, base_url):
        if soup is None:
            return None
        
        img_tags = soup.find_all('img')
        
        for img in img_tags:
            img_url = None
            
            for attr in ['data-src', 'data-original', 'data-url', 'src', 'data-lazy-src']:
                val = img.get(attr)
                if val and isinstance(val, str) and val.strip():
                    img_url = val.strip()
                    break
            
            if not img_url:
                srcset = img.get('srcset')
                if srcset and isinstance(srcset, str):
                    parts = srcset.split(',')
                    if parts:
                        first_part = parts[0].strip()
                        img_url = first_part.split()[0] if ' ' in first_part else first_part
            
            if img_url:
                if img_url.startswith('//'):
                    img_url = 'https:' + img_url
                elif img_url.startswith('/'):
                    img_url = urljoin(base_url, img_url)
                elif not img_url.startswith(('http://', 'https://')):
                    img_url = urljoin(base_url, img_url)
                
                if self._is_valid_image_url(img_url):
                    return img_url
        
        return None
    
    def _is_valid_image_url(self, url):
        if not url or not isinstance(url, str):
            return False
        
        parsed = urlparse(url)
        if not parsed.scheme or not parsed.netloc:
            return False
        
        if parsed.scheme not in ['http', 'https']:
            return False
        
        valid_extensions = ('.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp')
        path_lower = parsed.path.lower()
        
        if any(path_lower.endswith(ext) for ext in valid_extensions):
            return True
        
        if 'favicon' in path_lower or 'logo' in path_lower:
            return False
        
        if 'image' in path_lower or 'img' in path_lower or 'photo' in path_lower:
            return True
        
        return True
    
    def _load_image_from_url(self, img_url):
        try:
            if not img_url or not isinstance(img_url, str):
                return False
            
            parsed = urlparse(img_url)
            referer = f"{parsed.scheme}://{parsed.netloc}"
            
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                'Referer': referer,
                'Accept': 'image/avif,image/webp,image/apng,image/*,*/*;q=0.8'
            }
            
            response = requests.get(img_url, headers=headers, timeout=20)
            response.raise_for_status()
            
            img_data = response.content
            
            if len(img_data) < 100:
                return False
            
            img = Image.open(io.BytesIO(img_data))
            
            if img.mode in ('RGBA', 'P', 'LA'):
                background = Image.new('RGB', img.size, (255, 255, 255))
                if img.mode == 'RGBA':
                    if img.split()[3]:
                        background.paste(img, mask=img.split()[3])
                    else:
                        img = img.convert('RGB')
                elif img.mode == 'LA':
                    background.paste(img, mask=img.split()[1])
                else:
                    img = img.convert('RGB')
            elif img.mode != 'RGB':
                img = img.convert('RGB')
            
            return self._display_image(img)
            
        except Exception as e:
            print(f"加载图片失败 [{img_url[:50]}...]: {e}")
            return False
    
    def load_json(self):
        file_path = filedialog.askopenfilename(
            title="选择JSON文件",
            filetypes=[("JSON文件", "*.json"), ("所有文件", "*.*")]
        )
        if file_path:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    self.records = json.load(f)
                
                if not isinstance(self.records, list):
                    self.records = [self.records]
                
                self.current_json_path = file_path
                self.current_index = 0
                
                if self.records:
                    self._show_current_record()
                else:
                    messagebox.showinfo("提示", "JSON文件中没有记录")
                
                self._update_nav_buttons()
            except json.JSONDecodeError as e:
                messagebox.showerror("错误", f"JSON文件格式错误: {e}")
            except Exception as e:
                messagebox.showerror("错误", f"无法读取JSON文件: {e}")
    
    def _show_current_record(self):
        if 0 <= self.current_index < len(self.records):
            record = self.records[self.current_index]
            
            image_path = record.get("imagePath", "")
            content = record.get("content", "")
            
            if image_path and os.path.exists(image_path):
                self.current_image_path = image_path
                self._display_image(image_path)
                self.lbl_path.config(text=f"当前图像路径: {image_path}")
            else:
                self.lbl_image.config(image="", text=f"图像不存在:\n{image_path}")
                self.current_image_path = image_path if image_path else ""
                self.lbl_path.config(text=f"当前图像路径: {image_path if image_path else '无'}")
            
            self.txt_content.delete(1.0, tk.END)
            self.txt_content.insert(tk.END, content)
            
            self._update_status_label()
    
    def _update_status_label(self):
        total = len(self.records)
        current = self.current_index + 1 if self.current_index >= 0 else 0
        self.lbl_status.config(text=f"当前: {current}/{total}")
    
    def _update_nav_buttons(self):
        total = len(self.records)
        
        if total == 0 or self.current_index <= 0:
            self.btn_prev.config(state=tk.DISABLED)
        else:
            self.btn_prev.config(state=tk.NORMAL)
        
        if total == 0 or self.current_index >= total - 1:
            self.btn_next.config(state=tk.DISABLED)
        else:
            self.btn_next.config(state=tk.NORMAL)
        
        self._update_status_label()
    
    def save_json(self):
        file_path = filedialog.asksaveasfilename(
            title="保存图文记录",
            defaultextension=".json",
            filetypes=[("JSON文件", "*.json"), ("所有文件", "*.*")]
        )
        if file_path:
            new_record = {
                "imagePath": self.current_image_path,
                "content": self.txt_content.get(1.0, tk.END).strip()
            }
            
            try:
                if os.path.exists(file_path) and os.path.getsize(file_path) > 0:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        try:
                            data = json.load(f)
                            if not isinstance(data, list):
                                data = [data]
                        except json.JSONDecodeError:
                            data = []
                else:
                    data = []
                
                data.append(new_record)
                
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump(data, f, ensure_ascii=False, indent=2)
                
                self.records = data
                self.current_json_path = file_path
                self.current_index = len(data) - 1
                self._update_nav_buttons()
                
                messagebox.showinfo("成功", f"图文记录已保存到:\n{file_path}")
            except Exception as e:
                messagebox.showerror("错误", f"保存失败: {e}")
    
    def prev_record(self):
        if self.current_index > 0:
            self.current_index -= 1
            self._show_current_record()
            self._update_nav_buttons()
    
    def next_record(self):
        if self.current_index < len(self.records) - 1:
            self.current_index += 1
            self._show_current_record()
            self._update_nav_buttons()


def main():
    root = tk.Tk()
    app = ImageEditor(root)
    root.mainloop()


if __name__ == "__main__":
    main()
