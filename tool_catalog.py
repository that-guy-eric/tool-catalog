#!/usr/bin/env python3
# Tool Catalog - bench reference GUI for repair shops
# Copyright (C) 2026 Eric Collyer
# Licensed under GNU GPL v3 or later. See LICENSE / README.md.
"""Tool Catalog - bench reference GUI.
Search a tool, pull its schematic + parts list, build a repair report.
Data lives in catalog.json beside this file. Reports save to reports/.
No internal/company pricing is stored; reports carry a blank Company cost line.
"""
import json, os, sys, shutil, webbrowser, datetime
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "catalog.json")
REPORTS = os.path.join(BASE, "reports")


def load_catalog():
    with open(DATA, encoding="utf-8") as f:
        return json.load(f)["tools"]


def save_catalog(tools):
    with open(DATA, "w", encoding="utf-8") as f:
        json.dump({"tools": tools}, f, indent=2)


def build_report(tool, customer, serial, date, condition, work, status, needed):
    """needed: list of part dicts selected as parts needed."""
    lines = [
        f"# Tool Report - {tool['brand']} {tool['model']}",
        "",
        f"- Date: {date}",
        f"- Customer: {customer}",
        f"- Tool: {tool['brand']} {tool['model']}" + (f" ({tool['type']})" if tool.get('type') else ""),
        f"- Serial: {serial}",
        f"- Status: {status}",
        "- Company cost: ",
        "- Photo evidence (damage beyond normal use): ",
        "",
        "## Observed condition",
        condition or "(none recorded)",
        "",
        "## Work performed",
        work or "(none recorded)",
        "",
        "## Parts needed",
    ]
    if needed:
        lines.append("| Item | Part # | Description | Qty | Cross-ref | In stock? |")
        lines.append("|---|---|---|---|---|---|")
        for p in needed:
            lines.append(
                f"| {p.get('item','')} | {p.get('part','')} | {p.get('desc','')} "
                f"| {p.get('qty',1)} | {p.get('cross','')} | ask |"
            )
    else:
        lines.append("None.")
    lines += ["", "## Notes", tool.get("notes", "") or "(none)", ""]
    return "\n".join(lines)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Tool Catalog")
        self.geometry("1180x760")
        self.minsize(900, 600)
        self.tools = load_catalog()
        self.current = None
        self._build()
        self.refresh_list("")

    def _build(self):
        left = ttk.Frame(self, padding=8)
        left.pack(side="left", fill="y")
        ttk.Label(left, text="Search model / brand / part #").pack(anchor="w")
        self.search = ttk.Entry(left, width=34)
        self.search.pack(fill="x", pady=(2, 6))
        self.search.bind("<KeyRelease>", lambda e: self.refresh_list(self.search.get()))
        self.listbox = tk.Listbox(left, width=34, height=30)
        self.listbox.pack(fill="both", expand=True)
        self.listbox.bind("<<ListboxSelect>>", self.on_select)
        ttk.Button(left, text="Add tool", command=self.add_tool).pack(fill="x", pady=(6, 0))

        right = ttk.Frame(self, padding=8)
        right.pack(side="left", fill="both", expand=True)
        self.title_lbl = ttk.Label(right, text="Pick a tool", font=("TkDefaultFont", 16, "bold"))
        self.title_lbl.pack(anchor="w")
        self.sub_lbl = ttk.Label(right, text="", wraplength=760)
        self.sub_lbl.pack(anchor="w", pady=(0, 6))

        nb = ttk.Notebook(right)
        nb.pack(fill="both", expand=True)

        # Parts tab
        parts_tab = ttk.Frame(nb, padding=6)
        nb.add(parts_tab, text="Parts list")
        cols = ("item", "part", "desc", "qty", "cross")
        self.tree = ttk.Treeview(parts_tab, columns=cols, show="headings", selectmode="extended")
        for c, w in zip(cols, (60, 170, 340, 50, 180)):
            self.tree.heading(c, text=c.title() if c != "desc" else "Description")
            self.tree.column(c, width=w)
        self.tree.pack(fill="both", expand=True)
        ttk.Label(parts_tab, text="Select rows here to carry them into the report as parts needed.").pack(anchor="w", pady=4)
        btns = ttk.Frame(parts_tab)
        btns.pack(fill="x")
        ttk.Button(btns, text="Open schematic / parts diagram", command=self.open_schematic).pack(side="left")
        ttk.Button(btns, text="Add part to this tool", command=self.add_part).pack(side="left", padx=6)
        ttk.Button(btns, text="Import parts (paste)", command=self.import_parts).pack(side="left")
        ttk.Button(btns, text="Attach schematic file", command=self.attach_schematic).pack(side="left", padx=6)

        # Notes tab
        notes_tab = ttk.Frame(nb, padding=6)
        nb.add(notes_tab, text="Notes / quirks")
        self.notes = tk.Text(notes_tab, wrap="word", height=12)
        self.notes.pack(fill="both", expand=True)
        ttk.Button(notes_tab, text="Save notes", command=self.save_notes).pack(anchor="e", pady=4)

        # Report tab
        rep = ttk.Frame(nb, padding=6)
        nb.add(rep, text="Tool report")
        form = ttk.Frame(rep)
        form.pack(fill="x")
        self.fields = {}
        today = datetime.date.today().isoformat()
        for i, (label, default) in enumerate([
            ("Customer", ""), ("Serial", ""), ("Date", today),
            ("Status", "In progress"),
        ]):
            ttk.Label(form, text=label).grid(row=i, column=0, sticky="w", pady=2)
            e = ttk.Entry(form, width=50)
            e.insert(0, default)
            e.grid(row=i, column=1, sticky="ew", pady=2)
            self.fields[label] = e
        form.columnconfigure(1, weight=1)
        ttk.Label(rep, text="Observed condition (what you see, not presumed cause)").pack(anchor="w", pady=(8, 0))
        self.condition = tk.Text(rep, wrap="word", height=4)
        self.condition.pack(fill="x")
        ttk.Label(rep, text="Work performed").pack(anchor="w", pady=(8, 0))
        self.work = tk.Text(rep, wrap="word", height=4)
        self.work.pack(fill="x")
        ttk.Label(rep, text="Parts needed by item # (comma-separated, e.g. 12, 15, 18)").pack(anchor="w", pady=(8, 0))
        lookup = ttk.Frame(rep)
        lookup.pack(fill="x")
        self.item_input = ttk.Entry(lookup, width=40)
        self.item_input.pack(side="left")
        ttk.Button(lookup, text="Auto-fill parts", command=self.autofill_items).pack(side="left", padx=6)
        self.autofill_status = ttk.Label(lookup, text="")
        self.autofill_status.pack(side="left")
        self.needed_parts = []
        row = ttk.Frame(rep)
        row.pack(fill="x", pady=6)
        ttk.Button(row, text="Preview report", command=self.preview).pack(side="left")
        ttk.Button(row, text="Save report", command=self.save_report).pack(side="left", padx=6)
        self.preview_box = tk.Text(rep, wrap="word", height=12)
        self.preview_box.pack(fill="both", expand=True)

    def refresh_list(self, q):
        q = q.strip().lower()
        self.shown = []
        self.listbox.delete(0, "end")
        for t in self.tools:
            hay = f"{t['brand']} {t['model']} {t.get('type','')}".lower()
            hay += " " + " ".join(p.get("part", "") + " " + p.get("cross", "") for p in t.get("parts", []))
            if not q or q in hay.lower():
                self.shown.append(t)
                self.listbox.insert("end", f"{t['brand']} {t['model']}")

    def on_select(self, _event):
        sel = self.listbox.curselection()
        if not sel:
            return
        self.current = self.shown[sel[0]]
        t = self.current
        self.title_lbl.config(text=f"{t['brand']} {t['model']}")
        sub = t.get('type','') or t.get('category','')
        if t.get('fastener'):
            sub = (sub + "   |   " if sub else "") + f"Fastener: {t['fastener']}"
        self.sub_lbl.config(text=sub)
        # clear stale report state from previous tool
        self.needed_parts = []
        if hasattr(self, "item_input"):
            self.item_input.delete(0, "end")
            self.autofill_status.config(text="")
        if hasattr(self, "preview_box"):
            self.preview_box.delete("1.0", "end")
        self.tree.delete(*self.tree.get_children())
        for p in t.get("parts", []):
            self.tree.insert("", "end", values=(p.get("item", ""), p.get("part", ""),
                                                 p.get("desc", ""), p.get("qty", 1), p.get("cross", "")))
        self.notes.delete("1.0", "end")
        self.notes.insert("1.0", t.get("notes", ""))

    def open_schematic(self):
        if not self.current:
            return
        url = self.current.get("schematic", "").strip()
        if not url:
            path = filedialog.askopenfilename(title="Pick schematic PDF/image for this tool")
            if not path:
                return
            self.current["schematic"] = path
            save_catalog(self.tools)
            url = path
        if url.startswith("http"):
            webbrowser.open(url)
        else:
            p = url if os.path.isabs(url) else os.path.join(BASE, url)
            webbrowser.open("file://" + os.path.abspath(p))

    def save_notes(self):
        if not self.current:
            return
        self.current["notes"] = self.notes.get("1.0", "end").strip()
        save_catalog(self.tools)

    def _ask(self, title, labels):
        win = tk.Toplevel(self)
        win.title(title)
        entries = {}
        for i, label in enumerate(labels):
            ttk.Label(win, text=label).grid(row=i, column=0, sticky="w", padx=6, pady=3)
            e = ttk.Entry(win, width=44)
            e.grid(row=i, column=1, padx=6, pady=3)
            entries[label] = e
        result = {}
        def ok():
            result.update({k: v.get().strip() for k, v in entries.items()})
            win.destroy()
        ttk.Button(win, text="Save", command=ok).grid(row=len(labels), column=1, sticky="e", padx=6, pady=6)
        win.grab_set()
        self.wait_window(win)
        return result

    def add_tool(self):
        r = self._ask("Add tool", ["Brand", "Model", "Type", "Fastener", "Schematic URL or file"])
        if not r.get("Model"):
            return
        self.tools.append({"brand": r["Brand"], "model": r["Model"], "type": r["Type"],
                           "fastener": r["Fastener"], "schematic": r["Schematic URL or file"],
                           "notes": "", "parts": []})
        save_catalog(self.tools)
        self.refresh_list(self.search.get())

    def add_part(self):
        if not self.current:
            messagebox.showinfo("Tool Catalog", "Pick a tool first.")
            return
        r = self._ask("Add part", ["Item #", "Part #", "Description", "Qty", "Cross-ref"])
        if not (r.get("Part #") or r.get("Description")):
            return
        try:
            qty = int(r["Qty"] or 1)
        except ValueError:
            qty = 1
        self.current.setdefault("parts", []).append(
            {"item": r["Item #"], "part": r["Part #"], "desc": r["Description"],
             "qty": qty, "cross": r["Cross-ref"]})
        save_catalog(self.tools)
        self.on_select(None) if False else None
        # redraw parts
        self.tree.delete(*self.tree.get_children())
        for p in self.current["parts"]:
            self.tree.insert("", "end", values=(p.get("item", ""), p.get("part", ""),
                                                 p.get("desc", ""), p.get("qty", 1), p.get("cross", "")))


    def attach_schematic(self):
        if not self.current:
            messagebox.showinfo("Tool Catalog", "Pick a tool first.")
            return
        path = filedialog.askopenfilename(
            title="Pick schematic PDF/image",
            filetypes=[("Diagrams", "*.pdf *.png *.jpg *.jpeg"), ("All files", "*.*")])
        if not path:
            return
        folder = os.path.join(BASE, "schematics")
        os.makedirs(folder, exist_ok=True)
        name = f"{self.current['brand']}-{self.current['model']}-{os.path.basename(path)}"
        name = "".join(c if c.isalnum() or c in "-_." else "-" for c in name)
        shutil.copyfile(path, os.path.join(folder, name))
        self.current["schematic"] = os.path.join("schematics", name)
        save_catalog(self.tools)
        messagebox.showinfo("Tool Catalog", f"Schematic attached:\n{name}")

    def import_parts(self):
        if not self.current:
            messagebox.showinfo("Tool Catalog", "Pick a tool first.")
            return
        win = tk.Toplevel(self)
        win.title(f"Import parts - {self.current['brand']} {self.current['model']}")
        ttk.Label(win, text="Paste one part per line:  item, part #, description, qty, cross-ref\n"
                            "Commas or tabs both work. Qty and cross-ref optional.").pack(anchor="w", padx=8, pady=6)
        box = tk.Text(win, wrap="none", width=90, height=22)
        box.pack(fill="both", expand=True, padx=8)
        def do_import():
            added = 0
            for line in box.get("1.0", "end").splitlines():
                line = line.strip()
                if not line:
                    continue
                fields = [f.strip() for f in line.replace("\t", ",").split(",")]
                while len(fields) < 5:
                    fields.append("")
                item, part, desc, qty, cross = fields[:5]
                try:
                    qty = int(qty or 1)
                except ValueError:
                    qty = 1
                self.current.setdefault("parts", []).append(
                    {"item": item, "part": part, "desc": desc, "qty": qty, "cross": cross})
                added += 1
            save_catalog(self.tools)
            win.destroy()
            self.tree.delete(*self.tree.get_children())
            for p in self.current["parts"]:
                self.tree.insert("", "end", values=(p.get("item", ""), p.get("part", ""),
                                                     p.get("desc", ""), p.get("qty", 1), p.get("cross", "")))
            messagebox.showinfo("Tool Catalog", f"Imported {added} parts.")
        ttk.Button(win, text="Import", command=do_import).pack(anchor="e", padx=8, pady=6)
        win.grab_set()


    def autofill_items(self):
        if not self.current:
            messagebox.showinfo("Tool Catalog", "Pick a tool first.")
            return
        raw = self.item_input.get()
        wanted = [s.strip() for s in raw.replace(";", ",").split(",") if s.strip()]
        by_item = {}
        for p in self.current.get("parts", []):
            by_item.setdefault(str(p.get("item", "")).strip(), []).append(p)
        found, missing = [], []
        for w in wanted:
            if w in by_item:
                found.extend(by_item[w])
            else:
                missing.append(w)
        self.needed_parts = found
        msg = f"{len(found)} part(s) filled"
        if missing:
            msg += f"; not in catalog: {', '.join(missing)}"
        self.autofill_status.config(text=msg)
        self.preview()

    def report_text(self):
        if not self.current:
            messagebox.showinfo("Tool Catalog", "Pick a tool first.")
            return None
        needed = list(getattr(self, "needed_parts", []))
        seen = {(str(p.get("item","")), str(p.get("part",""))) for p in needed}
        for iid in self.tree.selection():
            v = self.tree.item(iid, "values")
            if (str(v[0]), str(v[1])) not in seen:
                needed.append({"item": v[0], "part": v[1], "desc": v[2], "qty": v[3], "cross": v[4]})
        return build_report(
            self.current,
            self.fields["Customer"].get().strip(),
            self.fields["Serial"].get().strip(),
            self.fields["Date"].get().strip(),
            self.condition.get("1.0", "end").strip(),
            self.work.get("1.0", "end").strip(),
            self.fields["Status"].get().strip(),
            needed,
        )

    def preview(self):
        text = self.report_text()
        if text:
            self.preview_box.delete("1.0", "end")
            self.preview_box.insert("1.0", text)

    def save_report(self):
        text = self.report_text()
        if not text:
            return
        os.makedirs(REPORTS, exist_ok=True)
        serial = self.fields["Serial"].get().strip() or "noserial"
        name = f"{self.fields['Date'].get().strip()}-{self.current['brand']}-{self.current['model']}-{serial}.md"
        name = "".join(c if c.isalnum() or c in "-_." else "-" for c in name)
        path = os.path.join(REPORTS, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        self.preview()
        messagebox.showinfo("Tool Catalog", f"Saved:\n{path}")


if __name__ == "__main__":
    App().mainloop()
