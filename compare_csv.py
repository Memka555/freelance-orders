"""Compare two local stock snapshots by SKU. Python 3.10+, standard library."""

import argparse
import csv
import re
from collections import Counter
from pathlib import Path


def load(path: Path) -> dict[str, int]:
    stock = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        first = stream.readline()
        delimiter = ";" if ";" in first else ","
        stream.seek(0)
        rows = csv.reader(stream, delimiter=delimiter, strict=True)
        header = [s.strip().casefold() for s in next(rows, [])]
        if sorted(header) != ["qty", "sku"]:
            raise ValueError(f"{path.name} — нужны две колонки sku и qty")
        key = header.index("sku")
        for row in rows:
            if not row:
                continue
            where = f"{path.name}, строка {rows.line_num}"
            if len(row) != 2:
                raise ValueError(f"{where} — нужно ровно два поля")
            sku, qty = row[key].strip(), row[1 - key].strip()
            if not sku or sku.startswith(("=", "+", "-", "@")) or not sku.isprintable():
                raise ValueError(f"{where} — проверьте артикул")
            if sku in stock:
                raise ValueError(f"{where} — повтор артикула {sku!r}")
            if not re.fullmatch(r"[0-9]{1,15}", qty):
                raise ValueError(
                    f"{where} — нужно целое неотрицательное число до 15 цифр"
                )
            stock[sku] = int(qty)
    return stock


def changes(before: dict[str, int], after: dict[str, int]):
    for sku in sorted(before.keys() | after.keys()):
        old, new = before.get(sku), after.get(sku)
        if old is None:
            status = "Добавлен"
        elif new is None:
            status = "Отсутствует"
        elif new != old:
            status = "Изменён"
        else:
            continue
        yield sku, old, new, (new or 0) - (old or 0), status


def compare(before: Path, after: Path, output: Path) -> Counter:
    left, right = load(before), load(after)
    totals = Counter()
    with output.open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream, delimiter=";")
        writer.writerow(["sku", "было", "стало", "разница", "статус"])
        for row in changes(left, right):
            writer.writerow(row)
            totals[row[-1]] += 1
    return totals


def gui():
    import tkinter as tk
    from tkinter import filedialog, messagebox

    root = tk.Tk()
    root.withdraw()
    try:
        paths = []
        for title in ("1 из 3 · Остатки до", "2 из 3 · Остатки после"):
            value = filedialog.askopenfilename(
                title=title, filetypes=[("CSV", "*.csv")]
            )
            if not value:
                return
            paths.append(Path(value))
        output = filedialog.asksaveasfilename(
            title="3 из 3 · Новый отчёт",
            defaultextension=".csv",
            initialfile="changes.csv",
            confirmoverwrite=False,
        )
        if not output:
            return
        result = compare(*paths, Path(output))
        messagebox.showinfo("Готово", f"Расхождений — {result.total()}\n{output}")
    except FileExistsError:
        messagebox.showerror(
            "Файл уже есть", "Выберите новое имя отчёта. Файл сохранён без изменений."
        )
    except (ValueError, OSError, csv.Error) as error:
        messagebox.showerror("Проверьте данные", str(error))
    finally:
        root.destroy()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="*", type=Path, metavar="CSV")
    args = parser.parse_args()
    if not args.files:
        gui()
    elif len(args.files) == 3:
        try:
            print("Расхождений —", compare(*args.files).total())
        except (ValueError, OSError, csv.Error) as error:
            parser.error(str(error))
    else:
        parser.error("Укажите три пути — до, после и новый отчёт")


if __name__ == "__main__":
    main()
