import ast
import json
import math
import operator
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import messagebox


class ExpressionError(ValueError):
    pass


class SafeExpressionEngine:
    BINARY_OPERATORS = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.Mod: operator.mod,
        ast.Pow: operator.pow,
        ast.FloorDiv: operator.floordiv,
    }
    UNARY_OPERATORS = {
        ast.UAdd: operator.pos,
        ast.USub: operator.neg,
    }
    CONSTANTS = {"pi": math.pi, "e": math.e}
    FUNCTIONS = {
        "abs": abs,
        "sin": math.sin,
        "cos": math.cos,
        "tan": math.tan,
        "asin": math.asin,
        "acos": math.acos,
        "atan": math.atan,
        "sqrt": math.sqrt,
        "log": math.log10,
        "ln": math.log,
        "exp": math.exp,
        "floor": math.floor,
        "ceil": math.ceil,
        "radians": math.radians,
        "degrees": math.degrees,
    }

    def evaluate(self, expression):
        expression = expression.strip().replace("×", "*").replace("÷", "/")
        if not expression:
            raise ExpressionError("Enter an expression")

        try:
            tree = ast.parse(expression, mode="eval")
            result = self._evaluate_node(tree.body)
        except ExpressionError:
            raise
        except (SyntaxError, TypeError, ZeroDivisionError, ValueError, OverflowError) as error:
            raise ExpressionError(str(error) or "Invalid expression") from error

        if isinstance(result, complex):
            raise ExpressionError("Complex results are not supported")
        if not math.isfinite(float(result)):
            raise ExpressionError("Result is outside the supported range")
        return result

    def _evaluate_node(self, node):
        if isinstance(node, ast.Constant):
            if isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
                return node.value
            raise ExpressionError("Only numbers are allowed")

        if isinstance(node, ast.Name):
            if node.id in self.CONSTANTS:
                return self.CONSTANTS[node.id]
            raise ExpressionError(f"Unknown name: {node.id}")

        if isinstance(node, ast.BinOp):
            operation = self.BINARY_OPERATORS.get(type(node.op))
            if operation is None:
                raise ExpressionError("Unsupported operator")
            left = self._evaluate_node(node.left)
            right = self._evaluate_node(node.right)
            if isinstance(node.op, ast.Pow) and abs(float(left)) > 10000:
                raise ExpressionError("Exponent is too large")
            try:
                return operation(left, right)
            except (ZeroDivisionError, OverflowError, ValueError) as error:
                raise ExpressionError(str(error) or "Calculation failed") from error

        if isinstance(node, ast.UnaryOp):
            operation = self.UNARY_OPERATORS.get(type(node.op))
            if operation is None:
                raise ExpressionError("Unsupported unary operator")
            return operation(self._evaluate_node(node.operand))

        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name) or node.func.id not in self.FUNCTIONS:
                raise ExpressionError("Unsupported function")
            if node.keywords:
                raise ExpressionError("Keyword arguments are not supported")
            arguments = [self._evaluate_node(argument) for argument in node.args]
            try:
                return self.FUNCTIONS[node.func.id](*arguments)
            except (TypeError, ValueError, OverflowError) as error:
                raise ExpressionError(str(error) or "Function calculation failed") from error

        raise ExpressionError("Unsupported expression")


class CalculatorAgent:
    def insight(self, expression, result=None, error=None):
        if error:
            if "zero" in str(error).lower():
                return "Division by zero detected. Add a non-zero divisor."
            return f"Check the expression: {error}"
        if result is None:
            if expression:
                return "Expression ready. Press Enter to calculate."
            return "Type an expression or use the keypad."

        magnitude = abs(float(result))
        if magnitude >= 1_000_000:
            return f"Large result detected: {magnitude:.3e}"
        if magnitude > 0 and magnitude < 0.001:
            return f"Small result detected: {magnitude:.3e}"
        if "%" in expression:
            return "Percentage calculation completed."
        return "Calculation completed successfully."


class CalculatorApp:
    THEMES = {
        "midnight": {
            "window": "#0B1020",
            "panel": "#111827",
            "panel_alt": "#182235",
            "display": "#101827",
            "text": "#F8FAFC",
            "muted": "#94A3B8",
            "accent": "#7C3AED",
            "accent_hover": "#8B5CF6",
            "operator": "#3B82F6",
            "danger": "#EF4444",
            "history": "#CBD5E1",
        },
        "light": {
            "window": "#E8EEF7",
            "panel": "#FFFFFF",
            "panel_alt": "#F1F5F9",
            "display": "#F8FAFC",
            "text": "#0F172A",
            "muted": "#64748B",
            "accent": "#6D28D9",
            "accent_hover": "#7C3AED",
            "operator": "#2563EB",
            "danger": "#DC2626",
            "history": "#334155",
        },
    }

    def __init__(self, root):
        self.root = root
        self.engine = SafeExpressionEngine()
        self.agent = CalculatorAgent()
        self.history = []
        self.memory = 0.0
        self.theme_name = "midnight"
        self.history_path = Path(__file__).resolve().with_name(".calculator_history.json")

        self.root.title("Nova - AI Calculator")
        self.root.geometry("760x620")
        self.root.minsize(680, 560)
        self.load_history()
        self.build_interface()
        self.apply_theme()
        self.bind_controls()

    def build_interface(self):
        self.root.grid_rowconfigure(0, weight=1)
        self.root.grid_columnconfigure(0, weight=3)
        self.root.grid_columnconfigure(1, weight=2)

        self.main_panel = tk.Frame(self.root, padx=16, pady=16)
        self.main_panel.grid(row=0, column=0, sticky="nsew")
        self.main_panel.grid_rowconfigure(1, weight=1)
        self.main_panel.grid_columnconfigure(0, weight=1)

        header = tk.Frame(self.main_panel)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        header.grid_columnconfigure(0, weight=1)

        self.brand_label = tk.Label(header, text="NOVA", font=("Segoe UI", 11, "bold"))
        self.brand_label.grid(row=0, column=0, sticky="w")
        self.theme_button = tk.Button(header, text="Theme", command=self.toggle_theme, font=("Segoe UI", 9),
                                      relief="flat", cursor="hand2", padx=12, pady=5)
        self.theme_button.grid(row=0, column=1)

        self.display_panel = tk.Frame(self.main_panel, padx=14, pady=12)
        self.display_panel.grid(row=1, column=0, sticky="ew")
        self.display_panel.grid_columnconfigure(0, weight=1)

        self.expression_label = tk.Label(self.display_panel, text="EXPRESSION", anchor="e",
                                         font=("Segoe UI", 9, "bold"))
        self.expression_label.grid(row=0, column=0, sticky="ew")

        self.expression_entry = tk.Entry(self.display_panel, font=("Segoe UI", 22),
                                         justify="right", relief="flat", bd=0)
        self.expression_entry.grid(row=1, column=0, sticky="ew", pady=(5, 8), ipady=10)
        self.expression_entry.bind("<KeyRelease>", self.preview_expression)
        self.expression_entry.bind("<Return>", lambda event: self.calculate())

        self.preview_label = tk.Label(self.display_panel, text="Type an expression",
                                      anchor="e", font=("Segoe UI", 11))
        self.preview_label.grid(row=2, column=0, sticky="ew")

        keypad = tk.Frame(self.main_panel)
        keypad.grid(row=2, column=0, sticky="nsew", pady=(12, 0))
        for column in range(5):
            keypad.grid_columnconfigure(column, weight=1)
        for row in range(6):
            keypad.grid_rowconfigure(row, weight=1)

        keys = [
            ("MC", "MR", "M+", "M-", "C"),
            ("(", ")", "%", "^", "back"),
            ("7", "8", "9", "/", "sqrt"),
            ("4", "5", "6", "*", "sin"),
            ("1", "2", "3", "-", "cos"),
            ("0", ".", "00", "+", "="),
        ]

        for row_index, row in enumerate(keys):
            for column_index, key in enumerate(row):
                action = lambda text=key: self.press_key(text)
                button = tk.Button(keypad, text=self.format_key(key), command=action, # type: ignore
                                   font=("Segoe UI", 12, "bold"), relief="flat",
                                   cursor="hand2", padx=4, pady=9)
                button.grid(row=row_index, column=column_index, sticky="nsew", padx=3, pady=3)
                setattr(button, "_nova_key", key)

        self.side_panel = tk.Frame(self.root, padx=14, pady=16)
        self.side_panel.grid(row=0, column=1, sticky="nsew")
        self.side_panel.grid_rowconfigure(2, weight=1)
        self.side_panel.grid_columnconfigure(0, weight=1)

        self.agent_title = tk.Label(self.side_panel, text="AI AGENT", font=("Segoe UI", 10, "bold"))
        self.agent_title.grid(row=0, column=0, sticky="w")

        self.agent_card = tk.Frame(self.side_panel, padx=12, pady=12)
        self.agent_card.grid(row=1, column=0, sticky="ew", pady=(8, 14))
        self.agent_card.grid_columnconfigure(0, weight=1)
        self.agent_status = tk.Label(self.agent_card, text="Nova is ready",
                                     font=("Segoe UI", 11), wraplength=220, justify="left")
        self.agent_status.grid(row=0, column=0, sticky="ew")

        history_header = tk.Frame(self.side_panel)
        history_header.grid(row=2, column=0, sticky="ew")
        history_header.grid_columnconfigure(0, weight=1)
        self.history_title = tk.Label(history_header, text="HISTORY", font=("Segoe UI", 10, "bold"))
        self.history_title.grid(row=0, column=0, sticky="w")
        self.clear_button = tk.Button(history_header, text="Clear", command=self.clear_history,
                                      font=("Segoe UI", 9), relief="flat", cursor="hand2")
        self.clear_button.grid(row=0, column=1)

        self.history_list = tk.Listbox(self.side_panel, font=("Segoe UI", 11),
                                       relief="flat", bd=0, highlightthickness=0,
                                       activestyle="none")
        self.history_list.grid(row=3, column=0, sticky="nsew", pady=(8, 0))
        self.history_list.bind("<Double-Button-1>", self.restore_history)

        self.status_label = tk.Label(self.root, text="Ready", anchor="w",
                                     font=("Segoe UI", 9), padx=12, pady=6)
        self.status_label.grid(row=1, column=0, columnspan=2, sticky="ew")

        self.refresh_history()

    def format_key(self, key):
        labels = {"back": "DEL", "sqrt": "sqrt", "^": "^", "C": "AC"}
        return labels.get(key, key)

    def apply_theme(self):
        colors = self.THEMES[self.theme_name]
        self.root.configure(bg=colors["window"])
        self.main_panel.configure(bg=colors["window"])
        self.side_panel.configure(bg=colors["panel"])
        self.brand_label.configure(bg=colors["window"], fg=colors["text"])
        self.theme_button.configure(bg=colors["panel_alt"], fg=colors["text"], activebackground=colors["accent"])
        self.agent_title.configure(bg=colors["panel"], fg=colors["accent"])
        self.agent_card.configure(bg=colors["panel_alt"])
        self.agent_status.configure(bg=colors["panel_alt"], fg=colors["text"])
        self.history_title.configure(bg=colors["panel"], fg=colors["muted"])
        self.clear_button.configure(bg=colors["panel"], fg=colors["muted"],
                                    activebackground=colors["panel_alt"])
        self.history_list.configure(bg=colors["panel"], fg=colors["history"],
                                    selectbackground=colors["accent"],
                                    selectforeground=colors["text"])
        self.status_label.configure(bg=colors["window"], fg=colors["muted"])

        display_panel = self.expression_entry.master
        display_panel.configure(bg=colors["display"]) # type: ignore
        self.expression_label.configure(bg=colors["display"], fg=colors["muted"])
        self.expression_entry.configure(bg=colors["display"], fg=colors["text"],
                                        insertbackground=colors["text"])
        self.preview_label.configure(bg=colors["display"], fg=colors["accent"])

        for child in self.main_panel.winfo_children():
            if isinstance(child, tk.Frame) and child is not display_panel:
                child.configure(bg=colors["window"])

        keypad = None
        for child in self.main_panel.winfo_children():
            if isinstance(child, tk.Frame) and child is not display_panel:
                if any(isinstance(grandchild, tk.Button) for grandchild in child.winfo_children()):
                    keypad = child
                    break
        if keypad:
            keypad.configure(bg=colors["window"])
            for button in keypad.winfo_children():
                key = getattr(button, "_nova_key", "")
                if key in {"=", "M+", "M-", "MC", "MR"}:
                    background = colors["accent"]
                elif key in {"+", "-", "*", "/", "^", "%"}:
                    background = colors["operator"]
                elif key in {"C", "back"}:
                    background = colors["danger"]
                else:
                    background = colors["panel_alt"]
                button.configure(bg=background, fg=colors["text"], # pyright: ignore[reportCallIssue]
                                 activebackground=colors["accent_hover"]) # type: ignore

    def toggle_theme(self):
        self.theme_name = "light" if self.theme_name == "midnight" else "midnight"
        self.apply_theme()

    def bind_controls(self):
        self.expression_entry.bind("<Escape>", lambda event: self.clear())
        self.root.bind("<Control-l>", lambda event: self.toggle_theme())
        self.root.bind("<Control-m>", lambda event: self.memory_recall())
        self.expression_entry.focus_set()

    def press_key(self, key):
        if key == "C":
            self.clear()
        elif key == "back":
            position = self.expression_entry.index(tk.INSERT)
            if position > 0:
                self.expression_entry.delete(position - 1, position)
        elif key == "=":
            self.calculate()
        elif key == "MC":
            self.memory = 0.0
            self.set_status("Memory cleared")
        elif key == "MR":
            self.memory_recall()
        elif key in {"M+", "M-"}:
            self.memory_add(key == "M+")
        elif key == "sqrt":
            self.insert_function("sqrt(")
        elif key in {"sin", "cos"}:
            self.insert_function(f"{key}(")
        elif key == "^":
            self.insert_text("**")
        elif key == "%":
            self.insert_text("/100")
        else:
            self.insert_text(key)
        self.expression_entry.focus_set()

    def insert_text(self, text):
        self.expression_entry.insert(tk.INSERT, text)
        self.preview_expression()

    def insert_function(self, text):
        selection = self.expression_entry.selection_get() if self.expression_entry.select_present() else ""
        if selection:
            self.expression_entry.delete(tk.SEL_FIRST, tk.SEL_LAST)
            self.expression_entry.insert(tk.INSERT, f"{text}{selection})")
        else:
            self.expression_entry.insert(tk.INSERT, text)
        self.preview_expression()

    def clear(self):
        self.expression_entry.delete(0, tk.END)
        self.preview_label.configure(text="Ready")
        self.agent_status.configure(text="Nova is ready")
        self.set_status("Cleared")

    def preview_expression(self, event=None):
        expression = self.expression_entry.get()
        try:
            result = self.engine.evaluate(expression)
            preview = self.format_number(result)
            self.preview_label.configure(text=f"= {preview}")
            self.agent_status.configure(text=self.agent.insight(expression, result=result))
            self.set_status("Preview updated")
        except ExpressionError as error:
            self.preview_label.configure(text="...")
            if expression:
                self.agent_status.configure(text=self.agent.insight(expression, error=error))
            else:
                self.agent_status.configure(text="Nova is ready")

    def calculate(self):
        expression = self.expression_entry.get().strip()
        if not expression:
            return

        try:
            result = self.engine.evaluate(expression)
            formatted = self.format_number(result)
            self.expression_entry.delete(0, tk.END)
            self.expression_entry.insert(0, formatted)
            self.preview_label.configure(text=f"{expression} =")
            self.agent_status.configure(text=self.agent.insight(expression, result=result))
            self.add_history(expression, formatted)
            self.set_status("Calculation complete")
        except ExpressionError as error:
            self.preview_label.configure(text="Calculation error")
            self.agent_status.configure(text=self.agent.insight(expression, error=error))
            self.set_status(str(error), error=True)

    def memory_add(self, add):
        try:
            value = float(self.expression_entry.get())
            self.memory += value if add else -value
            self.set_status(f"Memory {'added' if add else 'subtracted'}")
        except ValueError:
            self.set_status("Enter a number to update memory", error=True)

    def memory_recall(self):
        self.expression_entry.delete(0, tk.END)
        self.expression_entry.insert(0, self.format_number(self.memory))
        self.preview_expression()

    def add_history(self, expression, result):
        record = {"expression": expression, "result": result,
                  "timestamp": datetime.now().isoformat(timespec="seconds")}
        self.history.insert(0, record)
        self.history = self.history[:50]
        self.save_history()
        self.refresh_history()

    def refresh_history(self):
        self.history_list.delete(0, tk.END)
        for record in self.history:
            self.history_list.insert(tk.END, f"{record['expression']}  =  {record['result']}")

    def restore_history(self, event):
        selection = self.history_list.curselection()
        if not selection:
            return
        record = self.history[selection[0]]
        self.expression_entry.delete(0, tk.END)
        self.expression_entry.insert(0, record["expression"])
        self.expression_entry.focus_set()
        self.preview_expression()

    def clear_history(self):
        self.history = []
        self.save_history()
        self.refresh_history()
        self.set_status("History cleared")

    def load_history(self):
        try:
            if self.history_path.exists():
                data = json.loads(self.history_path.read_text(encoding="utf-8"))
                if isinstance(data, list):
                    self.history = data[:50]
        except (OSError, json.JSONDecodeError):
            self.history = []

    def save_history(self):
        try:
            self.history_path.write_text(json.dumps(self.history, indent=2), encoding="utf-8")
        except OSError as error:
            self.set_status(f"Could not save history: {error}", error=True)

    def set_status(self, message, error=False):
        colors = self.THEMES[self.theme_name]
        self.status_label.configure(text=message,
                                    fg=colors["danger"] if error else colors["muted"])

    @staticmethod
    def format_number(value):
        if isinstance(value, float) and value.is_integer():
            return str(int(value))
        if isinstance(value, float):
            text = f"{value:.12g}"
            return text
        return str(value)


def main():
    root = tk.Tk()
    CalculatorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
