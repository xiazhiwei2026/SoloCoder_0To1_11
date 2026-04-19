import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
from PIL import Image, ImageTk
import json
import os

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
        button_frame = tk.Frame(self.root)
        button_frame.pack(pady=10)
        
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
    
    def _display_image(self, image_path):
        try:
            img = Image.open(image_path)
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
        except Exception as e:
            self.lbl_image.config(image="", text=f"无法加载图像\n{e}")
            messagebox.showerror("错误", f"无法加载图像: {e}")
    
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
