import warnings

warnings.filterwarnings("ignore", category=DeprecationWarning)

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from datetime import datetime
import json
import os
import sys


class StoneTransportApp:
    def __init__(self, root):
        self.root = root
        self.root.title("石子运输计划管理")
        self.root.geometry("577x185")

        # 默认置顶状态
        self.is_topmost = True
        self.root.attributes('-topmost', True)

        # 数据文件路径 - 修复打包后的路径问题
        if getattr(sys, 'frozen', False):
            # 如果是打包后的exe
            self.data_file = os.path.join(os.path.dirname(sys.executable), "stone_transport_data.json")
        else:
            # 如果是开发环境
            self.data_file = "stone_transport_data.json"

        # 石子型号选项
        self.stone_types = ["石粉", "0.5", "1-3", "3-5", "5-8"]

        # 存储标签页数据
        self.tab_data = {}

        # 自动保存计时器
        self.auto_save_timer = None

        # 创建右键菜单
        self.create_context_menus()

        # 创建界面
        self.create_widgets()

        # 加载保存的数据
        self.load_data()

    def create_context_menus(self):
        # 创建标签页右键菜单
        self.tab_menu = tk.Menu(self.root, tearoff=0)
        self.tab_menu.add_command(label="关闭当前标签", command=self.close_current_tab)
        self.tab_menu.add_command(label="关闭其他标签", command=self.close_other_tabs)
        self.tab_menu.add_command(label="关闭所有标签", command=self.close_all_tabs)
        self.tab_menu.add_separator()
        self.tab_menu.add_command(label="重命名标签", command=self.rename_current_tab)
        self.tab_menu.add_separator()
        self.tab_menu.add_command(label="新建标签", command=self.create_new_tab)

        # 创建表格行右键菜单
        self.row_menu = tk.Menu(self.root, tearoff=0)
        self.row_menu.add_command(label="删除行", command=self.delete_selected_row)
        self.row_menu.add_command(label="清空行数据", command=self.clear_selected_row)
        self.row_menu.add_separator()
        self.row_menu.add_command(label="在上方插入行", command=lambda: self.insert_row_above())
        self.row_menu.add_command(label="在下方插入行", command=lambda: self.insert_row_below())

    def create_widgets(self):
        # 创建主框架
        main_frame = ttk.Frame(self.root, padding="3")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # 按钮框架
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=(0, 3))

        # 左侧按钮 - 只保留新建计划和保存数据按钮
        ttk.Button(button_frame, text="新建计划", command=self.create_new_tab).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(button_frame, text="保存数据", command=self.save_data).pack(side=tk.LEFT)

        # 右侧置顶按钮
        self.topmost_btn = ttk.Button(button_frame, text="取消置顶", command=self.toggle_topmost, width=8)
        self.topmost_btn.pack(side=tk.RIGHT, padx=(5, 0))

        # 创建自定义Notebook，支持关闭按钮
        self.notebook = CloseableNotebook(main_frame, self)
        self.notebook.pack(fill=tk.BOTH, expand=True)

        # 绑定标签切换事件
        self.notebook.bind("<<NotebookTabChanged>>", self.on_tab_changed)

        # 绑定右键菜单事件
        self.notebook.bind("<Button-3>", self.show_tab_context_menu)

        # 创建初始标签页
        self.create_new_tab()

    def toggle_topmost(self):
        """切换窗口置顶状态"""
        self.is_topmost = not self.is_topmost
        self.root.attributes('-topmost', self.is_topmost)

        if self.is_topmost:
            self.topmost_btn.config(text="取消置顶")
        else:
            self.topmost_btn.config(text="窗口置顶")

    def create_new_tab(self):
        # 获取当前日期作为默认标题
        current_date = datetime.now().strftime("%Y-%m-%d")
        default_title = current_date + " 计划销量"

        # 创建新标签页
        tab_frame = ttk.Frame(self.notebook, padding="3")
        tab_id = len(self.notebook.tabs())
        self.notebook.add(tab_frame, text=default_title)

        # 配置标签页网格
        tab_frame.columnconfigure(0, weight=1)
        tab_frame.rowconfigure(0, weight=1)  # 调整行配置

        # 创建表格容器 - 使用Frame包装，确保对齐
        table_container = ttk.Frame(tab_frame)
        table_container.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))  # 直接放在第0行
        table_container.columnconfigure(0, weight=1)
        table_container.rowconfigure(1, weight=1)

        # 创建表头框架
        header_frame = ttk.Frame(table_container)
        header_frame.grid(row=0, column=0, sticky=(tk.W, tk.E))

        # 配置表头列宽 - 使用固定宽度确保对齐（修改型号列宽度）
        # 重新调整各列宽度，型号列从60->80
        header_widths = [80, 130, 50, 45, 50, 130, 50]  # 像素宽度 - 修改了型号列

        # 表头 - 使用完整文字
        headers = ["型号", "客户名称", "计划销量", "销量", "剩余数量", "备注", "操作"]

        for i, (header, width) in enumerate(zip(headers, header_widths)):
            header_label = ttk.Label(header_frame, text=header, borderwidth=1, relief="solid",
                                     background="lightgray", padding="1", anchor=tk.CENTER)
            header_label.grid(row=0, column=i, sticky=(tk.W, tk.E), padx=(0, 1))
            header_frame.columnconfigure(i, minsize=width)

        # 创建表格内容框架（带滚动条）
        content_frame = ttk.Frame(table_container)
        content_frame.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        content_frame.columnconfigure(0, weight=1)
        content_frame.rowconfigure(0, weight=1)

        # 创建滚动框架
        canvas = tk.Canvas(content_frame, height=100)  # 减小表格高度以适应窗口
        scrollbar = ttk.Scrollbar(content_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))

        # 添加行按钮
        ttk.Button(tab_frame, text="添加行", command=lambda: self.add_row(tab_id)).grid(
            row=1, column=0, pady=(5, 0), sticky=tk.W)  # 调整到第1行

        # 存储标签页数据
        self.tab_data[tab_id] = {
            "table_container": table_container,
            "header_frame": header_frame,
            "canvas": canvas,
            "scrollable_frame": scrollable_frame,
            "rows": []
        }

        # 切换到新标签页
        self.notebook.select(tab_id)

        # 添加初始行
        self.add_row(tab_id)

    def add_row(self, tab_id):
        # 检查标签页是否存在
        if tab_id not in self.tab_data:
            print(f"错误: 标签页 {tab_id} 不存在")
            return

        current_tab = self.tab_data.get(tab_id)
        if not current_tab:
            print(f"错误: 无法获取标签页 {tab_id} 的数据")
            return

        row_index = len(current_tab["rows"])
        row_frame = ttk.Frame(current_tab["scrollable_frame"])
        row_frame.pack(fill=tk.X, pady=1)

        # 配置行框架的列宽，与表头一致（修改型号列宽度）
        col_widths = [80, 130, 50, 45, 50, 130, 50]  # 与表头相同的宽度，型号列从60->80

        for i, width in enumerate(col_widths):
            row_frame.columnconfigure(i, minsize=width)

        # 型号下拉框 - 调整宽度以匹配表头（修改width=10）
        stone_type = ttk.Combobox(row_frame, values=self.stone_types, state="readonly", width=10)
        stone_type.set(self.stone_types[0])
        stone_type.grid(row=0, column=0, padx=(0, 1), sticky=(tk.W, tk.E))

        # 绑定型号选择事件到自动保存
        stone_type.bind("<<ComboboxSelected>>", lambda e: self.schedule_auto_save())

        # 客户名称输入框
        customer_entry = ttk.Entry(row_frame, width=15)
        customer_entry.grid(row=0, column=1, padx=(0, 1), sticky=(tk.W, tk.E))

        # 绑定客户名称输入事件到自动保存
        customer_entry.bind("<KeyRelease>", lambda e: self.schedule_auto_save())

        # 计划销量输入框 - 缩小宽度
        planned_sale_var = tk.StringVar()
        planned_sale_entry = ttk.Entry(row_frame, textvariable=planned_sale_var, width=6)
        planned_sale_entry.grid(row=0, column=2, padx=(0, 1), sticky=(tk.W, tk.E))

        # 绑定计划销量输入事件到自动保存
        planned_sale_entry.bind("<KeyRelease>", lambda e: self.schedule_auto_save())

        # 销量输入框 - 缩小宽度
        sale_var = tk.StringVar()
        sale_entry = ttk.Entry(row_frame, textvariable=sale_var, width=5)
        sale_entry.grid(row=0, column=3, padx=(0, 1), sticky=(tk.W, tk.E))

        # 绑定销量输入事件到自动保存
        sale_entry.bind("<KeyRelease>", lambda e: self.schedule_auto_save())

        # 剩余数量标签（自动计算）- 缩小宽度
        remaining_var = tk.StringVar()
        remaining_var.set("0")
        remaining_label = ttk.Label(row_frame, textvariable=remaining_var,
                                    relief="solid", padding="1", width=6, anchor=tk.CENTER)
        remaining_label.grid(row=0, column=4, padx=(0, 1), sticky=(tk.W, tk.E))

        # 备注输入框
        remark_entry = ttk.Entry(row_frame, width=15)
        remark_entry.grid(row=0, column=5, padx=(0, 1), sticky=(tk.W, tk.E))

        # 绑定备注输入事件到自动保存
        remark_entry.bind("<KeyRelease>", lambda e: self.schedule_auto_save())

        # 删除按钮
        delete_btn = ttk.Button(row_frame, text="删除", width=4,
                                command=lambda rf=row_frame: self.delete_row(tab_id, rf))
        delete_btn.grid(row=0, column=6, padx=(2, 0))

        # 绑定右键菜单到行组件
        for widget in [stone_type, customer_entry, planned_sale_entry, sale_entry, remaining_label, remark_entry]:
            widget.bind("<Button-3>", lambda e, rf=row_frame: self.show_row_context_menu(e, rf))

        # 绑定计算剩余数量的事件 - 修复警告问题
        def calculate_remaining(*args):
            try:
                planned = int(planned_sale_var.get()) if planned_sale_var.get() else 0
                sold = int(sale_var.get()) if sale_var.get() else 0
                remaining = planned - sold
                remaining_var.set(str(remaining))
            except ValueError:
                remaining_var.set("0")

        # 使用新的trace_add方法避免警告
        if hasattr(planned_sale_var, 'trace_add'):
            planned_sale_var.trace_add('write', calculate_remaining)
            sale_var.trace_add('write', calculate_remaining)
        else:
            # 回退到旧的trace方法
            planned_sale_var.trace("w", calculate_remaining)
            sale_var.trace("w", calculate_remaining)

        # 存储行数据
        row_data = {
            "frame": row_frame,
            "stone_type": stone_type,
            "customer_entry": customer_entry,
            "planned_sale_entry": planned_sale_entry,
            "planned_sale_var": planned_sale_var,
            "sale_entry": sale_entry,
            "sale_var": sale_var,
            "remaining_var": remaining_var,
            "remark_entry": remark_entry,
            "delete_btn": delete_btn
        }

        current_tab["rows"].append(row_data)

        # 更新滚动区域
        current_tab["canvas"].configure(scrollregion=current_tab["canvas"].bbox("all"))

        # 自动保存
        self.schedule_auto_save()

    def schedule_auto_save(self):
        """安排自动保存，使用延迟防止频繁保存"""
        # 取消之前的定时器
        if self.auto_save_timer:
            self.root.after_cancel(self.auto_save_timer)

        # 设置新的定时器，延迟1秒后保存
        self.auto_save_timer = self.root.after(1000, self.auto_save)

    def auto_save(self):
        """执行自动保存"""
        try:
            self.save_data(silent=True)
        except Exception as e:
            # 自动保存失败不提示用户，避免干扰
            pass

    def show_tab_context_menu(self, event):
        # 显示标签页右键菜单
        try:
            self.tab_menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.tab_menu.grab_release()

    def show_row_context_menu(self, event, row_frame):
        # 存储当前选中的行
        self.selected_row_frame = row_frame
        # 显示行右键菜单
        try:
            self.row_menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.row_menu.grab_release()

    def delete_selected_row(self):
        if hasattr(self, 'selected_row_frame'):
            current_tab_id = self.notebook.index("current")
            self.delete_row(current_tab_id, self.selected_row_frame)
            # 自动保存
            self.schedule_auto_save()

    def clear_selected_row(self):
        if hasattr(self, 'selected_row_frame'):
            current_tab_id = self.notebook.index("current")
            current_tab = self.tab_data.get(current_tab_id)
            if not current_tab:
                return

            # 找到选中的行
            for row_data in current_tab["rows"]:
                if row_data["frame"] == self.selected_row_frame:
                    # 清空行数据
                    row_data["stone_type"].set(self.stone_types[0])
                    row_data["customer_entry"].delete(0, tk.END)
                    row_data["planned_sale_entry"].delete(0, tk.END)
                    row_data["sale_entry"].delete(0, tk.END)
                    row_data["remark_entry"].delete(0, tk.END)
                    break

            # 自动保存
            self.schedule_auto_save()

    def insert_row_above(self):
        if hasattr(self, 'selected_row_frame'):
            current_tab_id = self.notebook.index("current")
            current_tab = self.tab_data.get(current_tab_id)
            if not current_tab:
                return

            # 找到选中行的索引
            for i, row_data in enumerate(current_tab["rows"]):
                if row_data["frame"] == self.selected_row_frame:
                    # 在选中行上方插入新行
                    self.insert_row_at_index(current_tab_id, i)
                    break

            # 自动保存
            self.schedule_auto_save()

    def insert_row_below(self):
        if hasattr(self, 'selected_row_frame'):
            current_tab_id = self.notebook.index("current")
            current_tab = self.tab_data.get(current_tab_id)
            if not current_tab:
                return

            # 找到选中行的索引
            for i, row_data in enumerate(current_tab["rows"]):
                if row_data["frame"] == self.selected_row_frame:
                    # 在选中行下方插入新行
                    self.insert_row_at_index(current_tab_id, i + 1)
                    break

            # 自动保存
            self.schedule_auto_save()

    def insert_row_at_index(self, tab_id, index):
        # 检查标签页是否存在
        if tab_id not in self.tab_data:
            print(f"错误: 标签页 {tab_id} 不存在")
            return

        current_tab = self.tab_data.get(tab_id)
        if not current_tab:
            print(f"错误: 无法获取标签页 {tab_id} 的数据")
            return

        # 创建新行
        row_frame = ttk.Frame(current_tab["scrollable_frame"])

        # 配置行框架的列宽，与表头一致
        col_widths = [80, 130, 50, 45, 50, 130, 50]  # 型号列从60->80
        for i, width in enumerate(col_widths):
            row_frame.columnconfigure(i, minsize=width)

        # 型号下拉框 - 调整宽度以匹配表头（修改width=10）
        stone_type = ttk.Combobox(row_frame, values=self.stone_types, state="readonly", width=10)
        stone_type.set(self.stone_types[0])
        stone_type.grid(row=0, column=0, padx=(0, 1), sticky=(tk.W, tk.E))

        # 绑定型号选择事件到自动保存
        stone_type.bind("<<ComboboxSelected>>", lambda e: self.schedule_auto_save())

        # 客户名称输入框
        customer_entry = ttk.Entry(row_frame, width=15)
        customer_entry.grid(row=0, column=1, padx=(0, 1), sticky=(tk.W, tk.E))

        # 绑定客户名称输入事件到自动保存
        customer_entry.bind("<KeyRelease>", lambda e: self.schedule_auto_save())

        # 计划销量输入框 - 缩小宽度
        planned_sale_var = tk.StringVar()
        planned_sale_entry = ttk.Entry(row_frame, textvariable=planned_sale_var, width=6)
        planned_sale_entry.grid(row=0, column=2, padx=(0, 1), sticky=(tk.W, tk.E))

        # 绑定计划销量输入事件到自动保存
        planned_sale_entry.bind("<KeyRelease>", lambda e: self.schedule_auto_save())

        # 销量输入框 - 缩小宽度
        sale_var = tk.StringVar()
        sale_entry = ttk.Entry(row_frame, textvariable=sale_var, width=5)
        sale_entry.grid(row=0, column=3, padx=(0, 1), sticky=(tk.W, tk.E))

        # 绑定销量输入事件到自动保存
        sale_entry.bind("<KeyRelease>", lambda e: self.schedule_auto_save())

        # 剩余数量标签（自动计算）- 缩小宽度
        remaining_var = tk.StringVar()
        remaining_var.set("0")
        remaining_label = ttk.Label(row_frame, textvariable=remaining_var,
                                    relief="solid", padding="1", width=6, anchor=tk.CENTER)
        remaining_label.grid(row=0, column=4, padx=(0, 1), sticky=(tk.W, tk.E))

        # 备注输入框
        remark_entry = ttk.Entry(row_frame, width=15)
        remark_entry.grid(row=0, column=5, padx=(0, 1), sticky=(tk.W, tk.E))

        # 绑定备注输入事件到自动保存
        remark_entry.bind("<KeyRelease>", lambda e: self.schedule_auto_save())

        # 删除按钮
        delete_btn = ttk.Button(row_frame, text="删除", width=4,
                                command=lambda rf=row_frame: self.delete_row(tab_id, rf))
        delete_btn.grid(row=0, column=6, padx=(2, 0))

        # 绑定右键菜单到行组件
        for widget in [stone_type, customer_entry, planned_sale_entry, sale_entry, remaining_label, remark_entry]:
            widget.bind("<Button-3>", lambda e, rf=row_frame: self.show_row_context_menu(e, rf))

        # 绑定计算剩余数量的事件 - 修复警告问题
        def calculate_remaining(*args):
            try:
                planned = int(planned_sale_var.get()) if planned_sale_var.get() else 0
                sold = int(sale_var.get()) if sale_var.get() else 0
                remaining = planned - sold
                remaining_var.set(str(remaining))
            except ValueError:
                remaining_var.set("0")

        # 使用新的trace_add方法避免警告
        if hasattr(planned_sale_var, 'trace_add'):
            planned_sale_var.trace_add('write', calculate_remaining)
            sale_var.trace_add('write', calculate_remaining)
        else:
            # 回退到旧的trace方法
            planned_sale_var.trace("w", calculate_remaining)
            sale_var.trace("w", calculate_remaining)

        # 存储行数据
        row_data = {
            "frame": row_frame,
            "stone_type": stone_type,
            "customer_entry": customer_entry,
            "planned_sale_entry": planned_sale_entry,
            "planned_sale_var": planned_sale_var,
            "sale_entry": sale_entry,
            "sale_var": sale_var,
            "remaining_var": remaining_var,
            "remark_entry": remark_entry,
            "delete_btn": delete_btn
        }

        # 在指定位置插入行
        current_tab["rows"].insert(index, row_data)

        # 重新排列所有行
        for i, row in enumerate(current_tab["rows"]):
            row["frame"].pack_forget()
            row["frame"].pack(fill=tk.X, pady=1)

        # 更新滚动区域
        current_tab["canvas"].configure(scrollregion=current_tab["canvas"].bbox("all"))

    def delete_row(self, tab_id, row_frame):
        # 检查标签页是否存在
        if tab_id not in self.tab_data:
            print(f"错误: 标签页 {tab_id} 不存在")
            return

        current_tab = self.tab_data.get(tab_id)
        if not current_tab:
            print(f"错误: 无法获取标签页 {tab_id} 的数据")
            return

        for row_data in current_tab["rows"]:
            if row_data["frame"] == row_frame:
                row_data["frame"].destroy()
                current_tab["rows"].remove(row_data)
                break

        # 更新滚动区域
        current_tab["canvas"].configure(scrollregion=current_tab["canvas"].bbox("all"))

        # 自动保存
        self.schedule_auto_save()

    def close_current_tab(self):
        current_tab_id = self.notebook.index("current")
        self.close_tab_by_id(current_tab_id)

    def close_other_tabs(self):
        current_tab_id = self.notebook.index("current")

        # 确认关闭其他标签
        if not self.show_message_box("确认", "确定要关闭其他所有标签页吗？"):
            return

        # 关闭除当前标签外的所有标签
        tabs_to_close = []
        for i in range(len(self.notebook.tabs())):
            if i != current_tab_id:
                tabs_to_close.append(i)

        # 从后往前关闭，避免索引变化
        for tab_id in sorted(tabs_to_close, reverse=True):
            self.close_tab_by_id(tab_id, confirm=False)  # 不显示确认对话框

    def close_all_tabs(self):
        # 关闭所有标签页，但至少保留一个
        while len(self.notebook.tabs()) > 1:
            self.close_tab_by_id(len(self.notebook.tabs()) - 1, confirm=False)

    def close_tab_by_id(self, tab_id, confirm=True):
        # 至少保留一个标签页
        if len(self.notebook.tabs()) <= 1:
            self.show_message_box("警告", "至少需要保留一个标签页")
            return

        # 确认关闭
        if confirm and not self.show_message_box("确认", "确定要关闭此标签页吗？", is_question=True):
            return

        # 关闭标签页
        self.notebook.forget(tab_id)

        # 从数据中移除
        if tab_id in self.tab_data:
            del self.tab_data[tab_id]

        # 重新编号所有标签页数据
        new_tab_data = {}
        for old_id, tab_info in self.tab_data.items():
            if old_id > tab_id:
                new_tab_data[old_id - 1] = tab_info
            elif old_id < tab_id:
                new_tab_data[old_id] = tab_info

        self.tab_data = new_tab_data

        # 自动保存
        self.schedule_auto_save()

    def show_message_box(self, title, message, is_question=False):
        """显示消息框，临时取消窗口置顶以确保对话框可见"""
        # 临时取消窗口置顶
        self.root.attributes('-topmost', False)

        try:
            if is_question:
                result = messagebox.askyesno(title, message)
            else:
                messagebox.showinfo(title, message)
                result = True
        finally:
            # 恢复窗口置顶
            self.root.attributes('-topmost', self.is_topmost)

        return result

    def rename_current_tab(self):
        current_tab_id = self.notebook.index("current")

        # 临时取消窗口置顶
        self.root.attributes('-topmost', False)

        # 弹出对话框让用户输入新标题
        current_title = self.notebook.tab(current_tab_id, "text")
        new_title = simpledialog.askstring("重命名标签", "请输入新标题:", initialvalue=current_title)

        # 恢复窗口置顶
        self.root.attributes('-topmost', self.is_topmost)

        if new_title:
            # 更新标签页标题
            self.notebook.tab(current_tab_id, text=new_title)

            # 自动保存
            self.schedule_auto_save()

    def on_tab_changed(self, event):
        # 当切换标签页时更新滚动区域
        current_tab_id = self.notebook.index("current")
        current_tab = self.tab_data.get(current_tab_id)
        if current_tab and "canvas" in current_tab:
            current_tab["canvas"].configure(scrollregion=current_tab["canvas"].bbox("all"))

    def save_data(self, silent=False):
        try:
            data_to_save = {}

            for tab_id, tab_info in self.tab_data.items():
                if tab_id < len(self.notebook.tabs()):
                    tab_title = self.notebook.tab(tab_id, "text")
                    rows_data = []

                    for row_data in tab_info["rows"]:
                        row_info = {
                            "stone_type": row_data["stone_type"].get(),
                            "customer": row_data["customer_entry"].get(),
                            "planned_sale": row_data["planned_sale_var"].get(),
                            "sale": row_data["sale_var"].get(),
                            "remaining": row_data["remaining_var"].get(),
                            "remark": row_data["remark_entry"].get()
                        }
                        rows_data.append(row_info)

                    data_to_save[str(tab_id)] = {
                        "title": tab_title,
                        "rows": rows_data
                    }

            with open(self.data_file, 'w', encoding='utf-8') as f:
                json.dump(data_to_save, f, ensure_ascii=False, indent=2)

            if not silent:
                self.show_message_box("成功", "数据已保存")

        except Exception as e:
            if not silent:
                self.show_message_box("错误", f"保存数据时出错: {str(e)}")

    def load_data(self):
        if not os.path.exists(self.data_file):
            return

        try:
            with open(self.data_file, 'r', encoding='utf-8') as f:
                loaded_data = json.load(f)

            # 清除现有标签页（除了第一个）
            while len(self.notebook.tabs()) > 1:
                self.notebook.forget(1)
                # 从tab_data中移除对应的数据
                tab_id_to_remove = len(self.notebook.tabs())
                if tab_id_to_remove in self.tab_data:
                    del self.tab_data[tab_id_to_remove]

            # 加载数据到标签页
            for tab_id_str, tab_data in loaded_data.items():
                tab_id = int(tab_id_str)

                # 如果是第一个标签页，更新数据
                if tab_id == 0:
                    current_tab = self.tab_data.get(0)
                    if current_tab:
                        # 清除现有行
                        for row in current_tab["rows"]:
                            row["frame"].destroy()
                        current_tab["rows"] = []

                        # 添加保存的行
                        for row_info in tab_data["rows"]:
                            self.add_row(0)
                            new_row = current_tab["rows"][-1]
                            new_row["stone_type"].set(row_info["stone_type"])
                            new_row["customer_entry"].insert(0, row_info["customer"])
                            new_row["planned_sale_entry"].insert(0, row_info["planned_sale"])
                            new_row["sale_entry"].insert(0, row_info["sale"])
                            new_row["remark_entry"].insert(0, row_info["remark"])

                else:
                    # 创建新标签页
                    self.create_new_tab()
                    current_tab_id = len(self.notebook.tabs()) - 1
                    current_tab = self.tab_data.get(current_tab_id)

                    if current_tab:
                        # 清除现有行
                        for row in current_tab["rows"]:
                            row["frame"].destroy()
                        current_tab["rows"] = []

                        # 添加保存的行
                        for row_info in tab_data["rows"]:
                            self.add_row(current_tab_id)
                            new_row = current_tab["rows"][-1]
                            new_row["stone_type"].set(row_info["stone_type"])
                            new_row["customer_entry"].insert(0, row_info["customer"])
                            new_row["planned_sale_entry"].insert(0, row_info["planned_sale"])
                            new_row["sale_entry"].insert(0, row_info["sale"])
                            new_row["remark_entry"].insert(0, row_info["remark"])

        except Exception as e:
            self.show_message_box("警告", f"加载数据时出错: {str(e)}")


class CloseableNotebook(ttk.Notebook):
    """自定义Notebook，支持关闭按钮"""

    def __init__(self, parent, app):
        ttk.Notebook.__init__(self, parent)
        self.app = app
        self.bind("<ButtonPress-1>", self.on_close_press)
        self.bind("<ButtonRelease-1>", self.on_close_release)

    def on_close_press(self, event):
        """鼠标按下事件"""
        element = self.identify(event.x, event.y)

        if "close" in element:
            index = self.index("@%d,%d" % (event.x, event.y))
            self.state(['pressed'])
            self.active_close = index
            return "break"

    def on_close_release(self, event):
        """鼠标释放事件"""
        if not self.instate(['pressed']):
            return

        element = self.identify(event.x, event.y)
        index = self.index("@%d,%d" % (event.x, event.y))

        if "close" in element and self.active_close == index:
            self.app.close_tab_by_id(index)

        self.state(["!pressed"])
        self.active_close = None


def main():
    root = tk.Tk()
    app = StoneTransportApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()