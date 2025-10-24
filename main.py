# main.py
import json
import urllib.parse
import urllib.request
from datetime import datetime
import tkinter as tk
import ttkbootstrap as tb
from tkinter import messagebox

GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search?name={name}&count=1&language=ja"
FORECAST_URL = (
    "https://api.open-meteo.com/v1/forecast?"
    "latitude={lat}&longitude={lon}"
    "&daily=weathercode,temperature_2m_max,temperature_2m_min"
    "&timezone=auto"
)

WEATHER_CODE_JA = {
    0: "快晴", 1: "晴れ", 2: "晴れ時々くもり", 3: "くもり",
    45: "霧", 48: "霧（着氷霧）",
    51: "弱い霧雨", 53: "やや強い霧雨", 55: "強い霧雨",
    61: "弱い雨", 63: "やや強い雨", 65: "強い雨",
    66: "弱い氷雨", 67: "強い氷雨",
    71: "弱い雪", 73: "やや強い雪", 75: "強い雪", 77: "雪あられ",
    80: "にわか雨（弱）", 81: "にわか雨（中）", 82: "にわか雨（強）",
    85: "にわか雪（弱）", 86: "にわか雪（強）",
    95: "雷雨", 96: "ひょうを伴う雷雨（弱）", 99: "ひょうを伴う雷雨（強）",
}

def http_get_json(url: str):
    with urllib.request.urlopen(url, timeout=10) as resp:
        if resp.status != 200:
            raise RuntimeError(f"HTTP {resp.status}")
        return json.loads(resp.read().decode("utf-8"))

def geocode(name: str):
    url = GEOCODE_URL.format(name=urllib.parse.quote(name))
    data = http_get_json(url)
    results = data.get("results")
    if not results:
        return None
    top = results[0]
    return {
        "name": top.get("name"),
        "lat": top.get("latitude"),
        "lon": top.get("longitude"),
        "admin1": top.get("admin1") or "",
        "country": top.get("country") or "",
    }

def fetch_forecast(lat: float, lon: float):
    url = FORECAST_URL.format(lat=lat, lon=lon)
    data = http_get_json(url)
    daily = data.get("daily", {})
    dates = daily.get("time", [])
    wcodes = daily.get("weathercode", [])
    tmax = daily.get("temperature_2m_max", [])
    tmin = daily.get("temperature_2m_min", [])
    out = []
    for i in range(min(2, len(dates))):  # 今日・明日
        code = int(wcodes[i])
        out.append({
            "date": dates[i],
            "desc": WEATHER_CODE_JA.get(code, f"不明コード:{code}"),
            "tmax": tmax[i],
            "tmin": tmin[i],
        })
    return out

def format_date(yyyy_mm_dd: str):
    try:
        d = datetime.strptime(yyyy_mm_dd, "%Y-%m-%d").date()
        today = datetime.now().date()
        if d == today:
            return "今日"
        if (d - today).days == 1:
            return "明日"
        return f"{d.month}/{d.day}"
    except Exception:
        return yyyy_mm_dd

class App(tb.Window):
    def __init__(self):
        super().__init__(themename="minty")
        self.title("かんたん天気予報")
        self.geometry("900x600")
        self.resizable(False, False)

        # 背景（上:ほぼ白 → 下:淡い水色）
        self.canvas = tb.Canvas(self, width=900, height=600, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self._draw_gradient("#f8fdff", "#cceeff", height=600, width=900)

        # カード用に“白フレーム”スタイルだけ設定（ラベルはtk.Labelでbg指定）
        style = tb.Style()
        style.configure("Card.TFrame", background="#ffffff")

        container = tb.Frame(self.canvas, padding=25)
        self.canvas.create_window(450, 300, window=container)

        title = tb.Label(container, text="かんたん天気予報", font=("Meiryo", 24, "bold"))
        title.pack(pady=(0, 25))

        input_row = tb.Frame(container)
        input_row.pack(pady=15)

        self.entry = tb.Entry(input_row, width=35, font=("Meiryo", 14))
        self.entry.insert(0, "名古屋")
        self.entry.pack(side="left", padx=(0, 10))

        self.btn = tb.Button(input_row, text="予報を取得", bootstyle="primary", command=self.on_fetch)
        self.btn.pack(side="left")

        self.place_label = tb.Label(container, text="", font=("Meiryo", 13))
        self.place_label.pack(pady=(10, 20))

        self.card_today = self._make_card(container, "今日")
        self.card_today.pack(fill="x", pady=(0, 15))

        self.card_tomorrow = self._make_card(container, "明日")
        self.card_tomorrow.pack(fill="x")

        hint = tb.Label(container, text="都市名を入力して Enter でも実行できます。", 
                        font=("Meiryo", 11), foreground="#505860")
        hint.pack(pady=30)

        self.bind("<Return>", lambda e: self.on_fetch())

    def _draw_gradient(self, color1: str, color2: str, height: int, width: int):
        r1, g1, b1 = self.winfo_rgb(color1)
        r2, g2, b2 = self.winfo_rgb(color2)
        for i in range(height):
            ratio = i / max(1, height)
            r = int(r1 + (r2 - r1) * ratio) >> 8
            g = int(g1 + (g2 - g1) * ratio) >> 8
            b = int(b1 + (b2 - b1) * ratio) >> 8
            self.canvas.create_line(0, i, width, i, fill=f"#{r:02x}{g:02x}{b:02x}")

    def _make_card(self, parent, heading_text: str):
        # 白いカード（ttkフレーム）＋ その中身は tk.Label で背景を白に固定
        card = tb.Frame(parent, padding=20, style="Card.TFrame")
        heading = tk.Label(card, text=heading_text, font=("Meiryo", 16, "bold"), bg="#ffffff")
        heading.pack(anchor="w")
        value = tk.Label(card, text="—", font=("Meiryo", 15), bg="#ffffff")
        value.pack(anchor="w", pady=(5, 0))
        temps = tk.Label(card, text="", font=("Meiryo", 13), bg="#ffffff")
        temps.pack(anchor="w")
        card.value = value
        card.temps = temps
        return card

    def on_fetch(self):
        name = self.entry.get().strip()
        if not name:
            messagebox.showinfo("入力不足", "都市名を入れてください。")
            return
        try:
            geo = geocode(name)
            if not geo:
                messagebox.showinfo("見つかりません", "地名が見つかりませんでした。")
                return

            fc = fetch_forecast(geo["lat"], geo["lon"])
            place = f'{geo["name"]}（{geo["admin1"]} {geo["country"]}）'.replace("  ", " ").strip()
            self.place_label.config(text=place)

            if len(fc) >= 1:
                d1 = fc[0]
                self.card_today.value.config(text=f'{format_date(d1["date"])}：{d1["desc"]}')
                self.card_today.temps.config(text=f'最高 {d1["tmax"]:.1f}℃ / 最低 {d1["tmin"]:.1f}℃')
            else:
                self.card_today.value.config(text="予報を取得できませんでした。")
                self.card_today.temps.config(text="")

            if len(fc) >= 2:
                d2 = fc[1]
                self.card_tomorrow.value.config(text=f'{format_date(d2["date"])}：{d2["desc"]}')
                self.card_tomorrow.temps.config(text=f'最高 {d2["tmax"]:.1f}℃ / 最低 {d2["tmin"]:.1f}℃')
            else:
                self.card_tomorrow.value.config(text="—")
                self.card_tomorrow.temps.config(text="")

        except Exception as e:
            messagebox.showerror("取得エラー", f"予報の取得に失敗しました。（{e}）")

if __name__ == "__main__":
    App().mainloop()
